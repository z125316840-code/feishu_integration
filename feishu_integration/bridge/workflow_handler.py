import frappe
from feishu_integration.api.user_mapping import get_feishu_user_id, get_erpnext_user
from feishu_integration.api.client import get_client
from feishu_integration.bridge.card_builder import (
    build_approval_card,
    COLOR_GREEN,
    COLOR_RED,
)


def on_workflow_action(doc, method):
    """Hook: Workflow Action on_update.

    When a new Workflow Action is created (status=Open),
    send a Feishu approval card to the assigned approvers.
    """
    if doc.status != "Open":
        return

    # Dedup: check if we already sent a notification for this action
    cache_key = f"feishu_wf_notify_{doc.name}"
    if frappe.cache().get_value(cache_key):
        return

    # Get the reference document
    try:
        ref_doc = frappe.get_doc(doc.reference_doctype, doc.reference_name)
    except frappe.DoesNotExistError:
        return

    # Find approvers from workflow state roles
    approvers = _get_approvers_for_workflow_action(doc)
    if not approvers:
        return

    # Build card and send to each approver
    client = get_client()
    card = build_approval_card(ref_doc, doc, "")

    for approver_email in approvers:
        feishu_id = get_feishu_user_id(approver_email)
        if feishu_id:
            try:
                message_id = client.send_card_message(feishu_id, card)
                _store_notification_message_id(doc.name, feishu_id, message_id)
            except Exception as e:
                frappe.log_error(
                    title="Feishu: failed to send approval card",
                    message=f"User: {approver_email}, Error: {e}",
                )

    # Mark as sent (dedup, TTL=24h)
    frappe.cache().set_value(cache_key, True, expires_in_sec=86400)


def handle_card_action(action_value, open_id):
    """Handle card button click from approval card.

    Called by event_router when card.action.trigger event received.

    Args:
        action_value: dict with action, wf_action, ref_doctype, ref_name
        open_id: operator's feishu open_id
    """
    card_action = action_value.get("action", "")
    wf_action_name = action_value.get("wf_action", "")
    ref_doctype = action_value.get("ref_doctype", "")
    ref_name = action_value.get("ref_name", "")

    if not all([card_action, wf_action_name, ref_name]):
        frappe.log_error(
            title="Feishu: incomplete card action",
            message=str(action_value),
        )
        return

    # Verify user is an approver
    user = get_erpnext_user(open_id)
    if not user:
        _reply_card_error(open_id, "你的飞书账号未关联 ERPNext 用户")
        return

    # Get the workflow action
    try:
        wf_action = frappe.get_doc("Workflow Action", wf_action_name)
    except frappe.DoesNotExistError:
        _reply_card_error(open_id, "该审批已过期或不存在")
        return

    if wf_action.status != "Open":
        _reply_card_error(open_id, f"该审批状态已变为 {wf_action.status}")
        return

    try:
        if card_action == "approve":
            wf_action.apply_action("Approve")
            frappe.db.commit()
            _update_card(wf_action_name, f"✅ 已通过 - {ref_doctype} {ref_name}", COLOR_GREEN)
        elif card_action == "reject":
            wf_action.apply_action("Reject")
            frappe.db.commit()
            _update_card(wf_action_name, f"❌ 已驳回 - {ref_doctype} {ref_name}", COLOR_RED)
    except Exception as e:
        frappe.db.rollback()
        _reply_card_error(open_id, f"操作失败：{str(e)}")


# ── Internal helpers ───────────────────────────────────────────

def _get_approvers_for_workflow_action(wf_action):
    """Get list of approver email addresses for a workflow action."""
    # Try getting the current workflow state's allowed users
    try:
        ref_doc = frappe.get_doc(wf_action.reference_doctype, wf_action.reference_name)
        workflow_state = ref_doc.get("workflow_state")
        if workflow_state:
            wf_state = frappe.get_doc("Workflow State", workflow_state)
            if wf_state.allow_edit:
                approvers = set()
                for role_entry in wf_state.allow_edit:
                    role = role_entry.role
                    users = frappe.get_list(
                        "User",
                        filters=[
                            ["Has Role", "role", "=", role],
                            ["enabled", "=", 1],
                        ],
                        pluck="name",
                    )
                    for u in users:
                        approvers.add(u)
                return list(approvers)
    except Exception:
        pass

    # Fallback: get users with approval roles from workflow document states
    try:
        wf = frappe.get_doc("Workflow", wf_action.workflow_id)
        current_state = None
        for transition in wf.transitions:
            if transition.state == wf_action.status:
                current_state = wf.states.get(transition.next_state)
                break

        if current_state and current_state.allow_edit:
            approvers = set()
            for role_entry in current_state.allow_edit:
                users = frappe.get_list(
                    "User",
                    filters=[
                        ["Has Role", "role", "=", role_entry.role],
                        ["enabled", "=", 1],
                    ],
                    pluck="name",
                )
                for u in users:
                    approvers.add(u)
            return list(approvers)
    except Exception:
        pass

    return []


def _store_notification_message_id(wf_action_name, feishu_id, message_id):
    """Store message_id for card update after approval/rejection."""
    key = f"feishu_wf_msg_{wf_action_name}_{feishu_id}"
    frappe.cache().set_value(key, message_id, expires_in_sec=86400 * 7)


def _get_notification_message_ids(wf_action_name):
    """Get all message_ids for a workflow action."""
    key = f"feishu_wf_msg_ids_{wf_action_name}"
    ids = frappe.cache().get_value(key)
    return ids or []


def _update_card(wf_action_name, title, color):
    """Update all approval cards for this workflow action."""
    msg_key = f"feishu_wf_msg_ids_{wf_action_name}"
    msg_ids = frappe.cache().get_value(msg_key) or []

    client = get_client()
    card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "template": color,
        },
    }

    for msg_id in msg_ids:
        try:
            client.update_message(msg_id, card)
        except Exception:
            pass


def _reply_card_error(open_id, message):
    """Send an error message to the user."""
    from feishu_integration.bridge.card_builder import build_text_message
    try:
        client = get_client()
        client.send_text_message(open_id, build_text_message(message))
    except Exception:
        pass
