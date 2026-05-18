import frappe

COLOR_GREEN = "green"
COLOR_RED = "red"
COLOR_BLUE = "blue"
COLOR_PURPLE = "purple"


def _doc_link(doc):
    """Generate ERPNext document URL."""
    site = frappe.utils.get_url()
    return f"{site}/app/{doc.doctype.lower().replace(' ', '-')}/{doc.name}"


def _md_table(rows, headers):
    """Build a simple markdown table string for Lark cards."""
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def build_result_card(doc, title=None):
    """Generic result card showing key fields of a document."""
    if title is None:
        title = f"{doc.doctype} {doc.name}"

    meta = frappe.get_meta(doc.doctype)
    fields = []
    seen = set()
    for field in meta.fields:
        if field.fieldtype in ("Section Break", "Column Break", "Tab Break", "Table"):
            continue
        if field.fieldname in seen:
            continue
        seen.add(field.fieldname)
        val = doc.get(field.fieldname)
        if val:
            fields.append(f"**{field.label}**: {val}")
        if len(fields) >= 8:
            break

    content = "\n".join(fields)

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "template": COLOR_BLUE,
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": content},
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看详情"},
                        "type": "primary",
                        "url": _doc_link(doc),
                    }
                ],
            },
        ],
    }


def build_approval_card(ref_doc, workflow_action, approver_name):
    """Build an approval card with Approve/Reject buttons."""
    meta = frappe.get_meta(ref_doc.doctype)
    fields = []
    seen = set()
    for field in meta.fields:
        if field.fieldtype in (
            "Section Break", "Column Break", "Tab Break", "Table",
            "Attach", "Attach Image", "HTML", "Button", "Geolocation",
        ):
            continue
        if field.fieldname in seen:
            continue
        seen.add(field.fieldname)
        val = ref_doc.get(field.fieldname)
        if val and field.in_list_view:
            fields.append(f"**{field.label}**: {val}")
        if len(fields) >= 6:
            break

    # Add items table for transaction documents
    if ref_doc.get("items"):
        items = ref_doc.items[:5]
        rows = []
        for item in items:
            rows.append([
                item.item_code or "",
                str(item.qty or 0),
                item.uom or "",
                str(item.rate or 0),
            ])
        fields.append("")
        fields.append(_md_table(rows, ["物料", "数量", "单位", "单价"]))

    content = "\n".join(fields)

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {
                "tag": "plain_text",
                "content": f"待审批：{ref_doc.doctype} {ref_doc.name}",
            },
            "template": COLOR_PURPLE,
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": content},
            },
            {"tag": "hr"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "✅ 通过"},
                        "type": "primary",
                        "value": {
                            "action": "approve",
                            "wf_action": workflow_action.name,
                            "ref_doctype": ref_doc.doctype,
                            "ref_name": ref_doc.name,
                        },
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "❌ 驳回"},
                        "type": "danger",
                        "value": {
                            "action": "reject",
                            "wf_action": workflow_action.name,
                            "ref_doctype": ref_doc.doctype,
                            "ref_name": ref_doc.name,
                        },
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看详情"},
                        "url": _doc_link(ref_doc),
                    },
                ],
            },
        ],
    }


def build_form_card(doctype, given, missing, meta):
    """Build a form-filling card for missing required fields.

    Only supports text/select fields. Complex fields link to ERPNext.
    """
    elements = []
    elements.append({
        "tag": "div",
        "text": {
            "tag": "lark_md",
            "content": f"**{doctype}** - 请补全以下信息：\n\n已识别：",
        },
    })

    # Show what was parsed
    if given:
        given_text = "\n".join(f"- {k}: **{v}**" for k, v in given.items())
        elements.append({
            "tag": "div",
            "text": {"tag": "lark_md", "content": given_text},
        })

    # Show what's still missing
    elements.append({"tag": "hr"})
    missing_text = "\n".join(
        f"- {meta.get_label(f) or f}: `{meta.get_field(f).fieldtype}`"
        for f in missing[:8]
    )
    elements.append({
        "tag": "div",
        "text": {
            "tag": "lark_md",
            "content": f"仍需补充：\n{missing_text}\n\n请在 ERPNext 中完成填写",
        },
    })

    site = frappe.utils.get_url()
    elements.append({
        "tag": "action",
        "actions": [
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "在 ERPNext 中填写"},
                "type": "primary",
                "url": f"{site}/app/{doctype.lower().replace(' ', '-')}/new",
            }
        ],
    })

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": f"补全信息 - {doctype}"},
            "template": COLOR_BLUE,
        },
        "elements": elements,
    }


def build_query_card(doctype, results, columns):
    """Build a query results card as a markdown table."""
    if not results:
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "查询结果：空"},
                "template": COLOR_RED,
            },
        }

    rows = []
    for r in results[:20]:
        row = [str(r.get(c, "")) for c in columns]
        rows.append(row)

    table = _md_table(rows, columns)

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": f"查询结果 ({len(results)} 条)"},
            "template": COLOR_GREEN,
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": table},
            }
        ],
    }


def build_updated_card(original_card, header_title, header_color):
    """Clone a card with updated header (for approved/rejected state)."""
    card = dict(original_card)
    card["header"]["title"]["content"] = header_title
    card["header"]["template"] = header_color
    # Remove action buttons
    card["elements"] = [
        e for e in card.get("elements", [])
        if e.get("tag") != "action"
    ]
    return card


def build_text_message(text):
    """Build a text message content string for Feishu API."""
    import json as _json
    return _json.dumps({"text": text})
