import frappe
from feishu_integration.api.user_mapping import get_feishu_user_id
from feishu_integration.api.client import get_client
from feishu_integration.bridge.card_builder import build_text_message


def send_message(recipients, text):
    """Send a text message to one or more ERPNext users.

    Args:
        recipients: list of User emails/names, or a single string
        text: plain text message
    """
    feishu_ids = resolve_recipients(recipients)
    if not feishu_ids:
        return 0

    client = get_client()
    content = build_text_message(text)
    sent = 0
    for fid in feishu_ids:
        try:
            client.send_text_message(fid, content)
            sent += 1
        except Exception as e:
            frappe.log_error(
                title="Feishu push: failed to send message",
                message=f"Recipient: {fid}, Error: {e}",
            )
    return sent


def send_card(recipients, card, title=None):
    """Send a card message to one or more ERPNext users.

    Args:
        recipients: list of User emails/names, or a single string
        card: card JSON dict
        title: optional title for logging
    Returns: number of messages sent
    """
    feishu_ids = resolve_recipients(recipients)
    if not feishu_ids:
        return 0

    client = get_client()
    sent = 0
    for fid in feishu_ids:
        try:
            client.send_card_message(fid, card)
            sent += 1
        except Exception as e:
            frappe.log_error(
                title=f"Feishu push: failed to send card {title or ''}",
                message=f"Recipient: {fid}, Error: {e}",
            )
    return sent


def send_to_role(role, text=None, card=None):
    """Send a message to all users with a specific role.

    Args:
        role: role name string
        text: text message (optional)
        card: card dict (optional)
    Returns: number of messages sent
    """
    return send_message(f"role:{role}", text) if text else send_card(f"role:{role}", card)


def resolve_recipients(recipients):
    """Convert ERPNext recipients to feishu_user_id list.

    Supports:
        - User email/name string
        - "role:RoleName" format
        - "tag:TagName" format (placeholder)

    Returns: list of feishu_user_id strings
    """
    result = set()

    if isinstance(recipients, str):
        recipients = [recipients]

    for r in recipients:
        if not r:
            continue

        if isinstance(r, str) and r.startswith("role:"):
            role = r.split(":", 1)[1]
            users = frappe.get_list(
                "User",
                filters=[
                    ["Has Role", "role", "=", role],
                    ["enabled", "=", 1],
                ],
                pluck="name",
            )
            for user_email in users:
                fid = get_feishu_user_id(user_email)
                if fid:
                    result.add(fid)

        elif isinstance(r, str) and r.startswith("tag:"):
            tag = r.split(":", 1)[1]
            frappe.log(f"Feishu push: tag recipient not yet implemented: {tag}")
            continue

        elif isinstance(r, str):
            fid = get_feishu_user_id(r)
            if fid:
                result.add(fid)

        elif hasattr(r, "name"):
            fid = get_feishu_user_id(r)
            if fid:
                result.add(fid)

    return list(result)


# ── Built-in notification handlers ──────────────────────────────

def on_po_submit(doc, method):
    """Notify relevant people when a Purchase Order is submitted."""
    if doc.owner:
        send_message(doc.owner, f"采购订单 {doc.name} 已提交")


def on_pr_submit(doc, method):
    """Notify when Purchase Receipt is submitted."""
    if doc.owner:
        send_message(doc.owner, f"采购收货 {doc.name} 已提交")


def on_so_submit(doc, method):
    """Notify when Sales Order is submitted."""
    if doc.owner:
        send_message(doc.owner, f"销售订单 {doc.name} 已提交")


def on_wo_submit(doc, method):
    """Notify when Work Order is submitted."""
    if doc.owner:
        send_message(doc.owner, f"工单 {doc.name} 已创建")
