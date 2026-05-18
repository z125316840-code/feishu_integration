import re
import json
import frappe


# Command patterns: regex → (intent, doctype)
COMMAND_PATTERNS = [
    # Purchase
    (r"^/po\s+(.+?)\s+(.+?)\s+(\d+)", "create", "Purchase Order"),
    (r"^/查采购\s+(.+)", "query", "Purchase Order"),
    (r"^/查收货\s+(.+)", "query", "Purchase Receipt"),
    # Sales
    (r"^/so\s+(.+?)\s+(.+?)\s+(\d+)", "create", "Sales Order"),
    (r"^/查销售\s+(.+)", "query", "Sales Order"),
    # Stock
    (r"^/库存\s+(.+)", "query_stock", "Bin"),
    # Approval
    (r"^/待审批", "list_approvals", "Workflow Action"),
    (r"^/审批通过\s+(.+)", "approve", None),
    (r"^/审批驳回\s+(.+?)\s+(.*)", "reject", None),
    # CRM
    (r"^/创建客户\s+(.+?)\s+(.+?)\s+(\d+)", "create", "Customer"),
    (r"^/查客户\s+(.+)", "query", "Customer"),
    # Manufacturing
    (r"^/查工单\s+(.+)", "query", "Work Order"),
    (r"^/工单进度\s+(.+)", "query_progress", "Work Order"),
    # Help
    (r"^/帮助", "help", None),
    (r"^/help", "help", None),
]

# Param extraction per intent type
PARAM_MAP = {
    ("create", "Purchase Order"): ["supplier", "item_name", "qty"],
    ("create", "Sales Order"): ["customer", "item_name", "qty"],
    ("create", "Customer"): ["customer_name", "contact_name", "mobile"],
}

# NLP system prompt
NLP_SYSTEM_PROMPT = """You are an ERP data entry assistant. Parse the user's Chinese message into a structured intent.

Return ONLY valid JSON with these fields:
- intent: "create" | "query" | "query_stock" | "list_approvals" | "approve" | "reject"
- doctype: the target ERPNext DocType name (e.g. "Purchase Order", "Sales Order", "Customer", "Bin", "Work Order")
- params: dict of field values extracted from the message

If the message is unclear, return: {"intent": "unknown", "doctype": null, "params": {}}

Available doctypes: Purchase Order, Sales Order, Purchase Receipt, Customer, Bin, Work Order, Item"""


def parse(text, user_open_id=None):
    """Parse a user message into structured intent.

    Returns dict: {intent, doctype, params, source}
      source: "regex" or "nlp" or "fallback"
    """
    text = text.strip()

    # 1. Try regex patterns
    for pattern, intent, doctype in COMMAND_PATTERNS:
        m = re.match(pattern, text, re.IGNORECASE)
        if m:
            params = _extract_params(intent, doctype, m.groups())
            return {
                "intent": intent,
                "doctype": doctype,
                "params": params,
                "source": "regex",
            }

    # 2. Try NLP if enabled
    settings = frappe.get_single("Feishu Settings")
    if settings.enable_nlp and settings.llm_endpoint and settings.llm_api_key:
        nlp_result = _parse_via_nlp(text, settings)
        if nlp_result and nlp_result.get("intent") != "unknown":
            nlp_result["source"] = "nlp"
            return nlp_result

    # 3. Fallback
    return {
        "intent": "unknown",
        "doctype": None,
        "params": {},
        "source": "fallback",
        "help_text": _help_text(),
    }


def _extract_params(intent, doctype, groups):
    """Map regex groups to named params."""
    params = {}
    keys = PARAM_MAP.get((intent, doctype), [])
    for i, key in enumerate(keys):
        if i < len(groups):
            params[key] = groups[i].strip()
    # Special handling
    if intent == "query" and groups:
        params["name_or_id"] = groups[0].strip()
    if intent == "query_stock" and groups:
        params["item_name"] = groups[0].strip()
    if intent == "approve" and groups:
        params["doc_name"] = groups[0].strip()
    if intent == "reject" and groups:
        params["doc_name"] = groups[0].strip()
        if len(groups) > 1 and groups[1]:
            params["reason"] = groups[1].strip()
    return params


def _parse_via_nlp(text, settings):
    """Send text to LLM for intent parsing."""
    import requests

    try:
        resp = requests.post(
            settings.llm_endpoint,
            headers={
                "Authorization": f"Bearer {settings.get_password('llm_api_key')}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.llm_model or "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": NLP_SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
                "temperature": 0,
                "max_tokens": 300,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        # Strip markdown code fences if present
        if content.startswith("```"):
            content = content.split("\n", 1)[1]
            if content.endswith("```"):
                content = content[:-3]
        return json.loads(content)
    except Exception:
        return None


def _help_text():
    """Build help text for users."""
    return (
        "支持的命令：\n"
        "**采购**\n"
        "  `/po <供应商> <物料> <数量>` — 创建采购订单\n"
        "  `/查采购 <编号>` — 查询采购订单\n"
        "  `/查收货 <编号>` — 查询收货单\n"
        "**销售**\n"
        "  `/so <客户> <物料> <数量>` — 创建销售订单\n"
        "  `/查销售 <编号>` — 查询销售订单\n"
        "**库存**\n"
        "  `/库存 <物料>` — 查询库存\n"
        "**审批**\n"
        "  `/待审批` — 查看待审批列表\n"
        "  `/审批通过 <编号>` — 通过审批\n"
        "  `/审批驳回 <编号> <原因>` — 驳回审批\n"
        "**客户**\n"
        "  `/创建客户 <名称> <联系人> <电话>` — 创建客户\n"
        "  `/查客户 <名称>` — 查询客户\n"
        "**制造**\n"
        "  `/查工单 <编号>` — 查询工单\n"
        "  `/工单进度 <编号>` — 查工单进度\n"
        "**其他**\n"
        "  `/帮助` — 显示此帮助"
    )
