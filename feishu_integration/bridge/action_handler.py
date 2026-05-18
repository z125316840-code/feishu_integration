import frappe
from frappe import _
from feishu_integration.api.user_mapping import get_erpnext_user
from feishu_integration.bridge.card_builder import (
    build_result_card,
    build_form_card,
    build_query_card,
)
from feishu_integration.api.client import get_client

# ── Required field strategy registry ──────────────────────────

DOCTYPE_SCHEMA = {
    "Purchase Order": {
        "auto_fill": {
            "company": lambda user: frappe.defaults.get_user_default("company") or frappe.defaults.get_global_default("company"),
            "posting_date": lambda: frappe.utils.today(),
            "currency": lambda: frappe.defaults.get_global_default("currency") or "CNY",
        },
        "smart_fill": {
            "supplier": {
                "lookup": "Supplier",
                "map": {"supplier_name": "supplier", "default_price_list": "buying_price_list"},
            },
            "items[].item_code": {
                "lookup": "Item",
                "map": {"item_name": "item_code", "stock_uom": "uom"},
            },
        },
        "card_fill": ["schedule_date", "set_warehouse", "buying_price_list"],
    },
    "Sales Order": {
        "auto_fill": {
            "company": lambda user: frappe.defaults.get_user_default("company") or frappe.defaults.get_global_default("company"),
            "posting_date": lambda: frappe.utils.today(),
            "currency": lambda: frappe.defaults.get_global_default("currency") or "CNY",
        },
        "smart_fill": {
            "customer": {
                "lookup": "Customer",
                "map": {"customer_name": "customer"},
            },
            "items[].item_code": {
                "lookup": "Item",
                "map": {"item_name": "item_code", "stock_uom": "uom"},
            },
        },
        "card_fill": ["delivery_date", "set_warehouse", "selling_price_list"],
    },
    "Customer": {
        "auto_fill": {
            "customer_type": lambda: "Company",
            "customer_group": lambda: "Commercial",
            "territory": lambda: "All Territories",
        },
        "smart_fill": {},
        "card_fill": [],
    },
}


class ActionResult:
    def __init__(self, success, message="", data=None, card=None):
        self.success = success
        self.message = message
        self.data = data
        self.card = card


# ── Permission check ──────────────────────────────────────────

def _check_perm(feishu_open_id, doctype, perm_type="create"):
    """Check if the mapped ERPNext user has permission for this action."""
    user = get_erpnext_user(feishu_open_id)
    if not user:
        return None, ActionResult(False, "你的飞书账号未关联 ERPNext 用户，请联系管理员绑定")
    has_perm = frappe.has_permission(doctype, perm_type, user=user.name)
    if not has_perm:
        return user, ActionResult(False, f"你没有 {doctype} 的{perm_type}权限")
    return user, None


# ── Auto-fill + smart-fill ────────────────────────────────────

def _apply_fills(doctype, params, user):
    """Apply auto_fill and smart_fill to params. Returns (params, still_missing)."""
    schema = DOCTYPE_SCHEMA.get(doctype, {})
    meta = frappe.get_meta(doctype)
    filled = dict(params)

    # Auto fill
    for fieldname, fn in schema.get("auto_fill", {}).items():
        if fieldname not in filled or not filled[fieldname]:
            filled[fieldname] = fn(user) if callable(fn) else fn

    # Smart fill: lookup linked doctype for defaults
    for param_key, config in schema.get("smart_fill", {}).items():
        lookup_doctype = config["lookup"]
        lookup_value = filled.get(param_key)
        if not lookup_value:
            continue
        # Find the linked doc by name or ID
        linked = frappe.db.get_value(
            lookup_doctype,
            {"name": lookup_value},
            list(config["map"].values()) + ["name"],
            as_dict=True,
        )
        if not linked:
            # Try by other fields
            linked = frappe.db.get_value(
                lookup_doctype,
                {"name": ("like", f"%{lookup_value}%")},
                list(config["map"].values()) + ["name"],
                as_dict=True,
            )
        if linked:
            for source_field, target_field in config["map"].items():
                val = linked.get(source_field)
                if val and (target_field not in filled or not filled[target_field]):
                    # Handle items[] nested paths
                    if "items[]" in target_field:
                        tgt = target_field.replace("items[].", "")
                        if "items" not in filled:
                            filled["items"] = [{}]
                        if tgt not in filled["items"][0]:
                            filled["items"][0][tgt] = val
                    else:
                        filled[target_field] = val
            # Always set the linked doc name
            if "name" in linked:
                if "items[]" in param_key:
                    pass  # item name is handled separately
                else:
                    filled[param_key] = linked["name"]

    # Check what's still missing from required fields
    required = [f.fieldname for f in meta.fields if f.reqd]
    card_fill = schema.get("card_fill", [])
    missing = []
    for fname in required:
        if fname not in filled or not filled[fname]:
            # Skip auto-generated fields
            if fname in ("naming_series", "amended_from", "docstatus"):
                continue
            if fname not in card_fill:
                # This is a hard-missing field
                missing.append(fname)

    card_missing = [f for f in card_fill if f not in filled or not filled[f]]

    return filled, missing, card_missing


# ── Main handler ──────────────────────────────────────────────

def handle(parsed, feishu_open_id):
    """Execute the parsed intent.

    Args:
        parsed: dict from intent_parser.parse()
        feishu_open_id: sender's open_id

    Returns: ActionResult
    """
    intent = parsed["intent"]
    doctype = parsed["doctype"]
    params = parsed["params"]

    handlers = {
        "create": _handle_create,
        "query": _handle_query,
        "query_stock": _handle_query_stock,
        "list_approvals": _handle_list_approvals,
        "approve": _handle_approve_single,
        "reject": _handle_reject_single,
        "help": _handle_help,
        "unknown": _handle_unknown,
    }

    handler = handlers.get(intent, _handle_unknown)
    return handler(doctype, params, feishu_open_id)


def _handle_create(doctype, params, open_id):
    """Create a document, with required field handling."""
    user, perm_err = _check_perm(open_id, doctype, "create")
    if perm_err:
        return perm_err

    filled, hard_missing, card_missing = _apply_fills(doctype, params, user)

    # Hard missing: can't create
    if hard_missing:
        meta = frappe.get_meta(doctype)
        labels = [meta.get_label(f) or f for f in hard_missing]
        return ActionResult(
            False,
            f"缺少必填项：{', '.join(labels)}。请提供更多信息后重试。",
        )

    # Card missing: need user to fill
    if card_missing:
        meta = frappe.get_meta(doctype)
        card = build_form_card(doctype, params, card_missing, meta)
        return ActionResult(
            True,
            f"请补全 {doctype} 的 {len(card_missing)} 个字段",
            card=card,
        )

    # All fields ready, create
    try:
        # Build items properly for transaction doctypes
        if "items" in filled and isinstance(filled.get("items"), list):
            items = filled.pop("items")
        else:
            items = []

        doc = frappe.get_doc({"doctype": doctype, **filled})
        for item_data in items:
            # Resolve item_code
            if "item_code" not in item_data and "item_name" in item_data:
                item_code = frappe.db.get_value(
                    "Item", {"item_name": ("like", f"%{item_data['item_name']}%")}, "name"
                )
                if item_code:
                    item_data["item_code"] = item_code
            doc.append("items", item_data)

        doc.insert()
        frappe.db.commit()

        card = build_result_card(doc)
        return ActionResult(
            True,
            f"✅ {doctype} {doc.name} 已创建",
            data={"name": doc.name},
            card=card,
        )
    except Exception as e:
        frappe.db.rollback()
        return ActionResult(False, f"创建失败：{str(e)}")


def _handle_query(doctype, params, open_id):
    """Query a document by name or ID."""
    user, perm_err = _check_perm(open_id, doctype, "read")
    if perm_err:
        return perm_err

    name_or_id = params.get("name_or_id", "")
    if not name_or_id:
        return ActionResult(False, "请提供要查询的编号")

    doc = frappe.db.get_value(
        doctype, name_or_id,
        ["name", "status", "docstatus", "modified"],
        as_dict=True,
    )
    if not doc:
        # Try wildcard
        results = frappe.db.get_list(
            doctype,
            filters={"name": ("like", f"%{name_or_id}%")},
            fields=["name", "status", "docstatus", "modified"],
            limit=10,
        )
        if not results:
            return ActionResult(False, f"未找到 {doctype} {name_or_id}")
        card = build_query_card(doctype, results, ["name", "status", "docstatus", "modified"])
        return ActionResult(True, card=card)

    full_doc = frappe.get_doc(doctype, doc["name"])
    card = build_result_card(full_doc)
    return ActionResult(True, card=card)


def _handle_query_stock(doctype, params, open_id):
    """Query stock levels for an item."""
    user, perm_err = _check_perm(open_id, "Bin", "read")
    if perm_err:
        return perm_err

    item_name = params.get("item_name", "")
    if not item_name:
        return ActionResult(False, "请提供物料名称")

    # Find item
    item_code = frappe.db.get_value(
        "Item", {"item_name": ("like", f"%{item_name}%")}, "name"
    )
    if not item_code:
        return ActionResult(False, f"未找到物料 {item_name}")

    bins = frappe.db.get_list(
        "Bin",
        filters={"item_code": item_code, "actual_qty": (">", 0)},
        fields=["warehouse", "actual_qty", "reserved_qty", "projected_qty"],
        limit=10,
    )
    if not bins:
        return ActionResult(True, message=f"物料 {item_name} 暂无库存")

    # Add safety stock
    safety_stock = frappe.db.get_value("Item", item_code, "safety_stock")

    rows = []
    for b in bins:
        status = "✅" if b.actual_qty > (safety_stock or 0) else "⚠️"
        rows.append({
            "warehouse": b.warehouse,
            "qty": b.actual_qty,
            "reserved": b.reserved_qty,
            "available": b.projected_qty,
            "status": status,
        })

    card = build_query_card(
        "Bin", rows, ["warehouse", "qty", "reserved", "available", "status"]
    )

    if safety_stock:
        card["elements"].insert(0, {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{item_code}** | 安全库存：{safety_stock}",
            },
        })

    return ActionResult(True, card=card)


def _handle_list_approvals(doctype, params, open_id):
    """List pending workflow approvals for current user."""
    user, perm_err = _check_perm(open_id, "Workflow Action", "read")
    if perm_err:
        return perm_err

    actions = frappe.db.get_list(
        "Workflow Action",
        filters={"status": "Open"},
        fields=["name", "reference_doctype", "reference_name", "creation"],
        order_by="creation desc",
        limit=10,
    )

    if not actions:
        return ActionResult(True, message="当前没有待审批的文档")

    rows = []
    for a in actions:
        rows.append({
            "doc": f"{a.reference_doctype} {a.reference_name}",
            "time": str(a.creation)[:19],
            "action": a.name,
        })

    card = build_query_card(
        "Workflow Action", rows, ["doc", "time", "action"]
    )
    return ActionResult(True, card=card)


def _handle_approve_single(doctype, params, open_id):
    """Approve a document by name."""
    doc_name = params.get("doc_name", "")
    if not doc_name:
        return ActionResult(False, "请提供要审批的文档编号")

    user = get_erpnext_user(open_id)
    if not user:
        return ActionResult(False, "飞书账号未关联 ERPNext 用户")

    # Find open workflow action for this document
    wf_action = frappe.db.get_value(
        "Workflow Action",
        {"reference_name": doc_name, "status": "Open"},
        "name",
    )
    if not wf_action:
        return ActionResult(False, f"未找到 {doc_name} 的待审批记录")

    try:
        action_doc = frappe.get_doc("Workflow Action", wf_action)
        action_doc.apply_action("Approve")
        frappe.db.commit()
        return ActionResult(True, f"✅ {doc_name} 已通过")
    except Exception as e:
        frappe.db.rollback()
        return ActionResult(False, f"审批失败：{str(e)}")


def _handle_reject_single(doctype, params, open_id):
    """Reject a document with reason."""
    doc_name = params.get("doc_name", "")
    reason = params.get("reason", "驳回")

    user = get_erpnext_user(open_id)
    if not user:
        return ActionResult(False, "飞书账号未关联 ERPNext 用户")

    wf_action = frappe.db.get_value(
        "Workflow Action",
        {"reference_name": doc_name, "status": "Open"},
        "name",
    )
    if not wf_action:
        return ActionResult(False, f"未找到 {doc_name} 的待审批记录")

    try:
        action_doc = frappe.get_doc("Workflow Action", wf_action)
        action_doc.apply_action("Reject")
        frappe.db.commit()
        return ActionResult(True, f"❌ {doc_name} 已驳回：{reason}")
    except Exception as e:
        frappe.db.rollback()
        return ActionResult(False, f"驳回失败：{str(e)}")


def _handle_help(doctype, params, open_id):
    """Return help text."""
    from feishu_integration.bridge.intent_parser import _help_text
    return ActionResult(True, _help_text())


def _handle_unknown(doctype, params, open_id):
    """Return fallback help."""
    help_text = params.get("help_text", "")
    if not help_text:
        from feishu_integration.bridge.intent_parser import _help_text
        help_text = _help_text()
    return ActionResult(True, f"无法理解你的消息。{help_text}")
