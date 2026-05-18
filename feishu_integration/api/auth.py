import frappe
from frappe import _
from feishu_integration.api.client import get_client
from feishu_integration.api.user_mapping import (
    get_erpnext_user,
    link_feishu_user,
    find_user_by_mobile,
    find_user_by_email,
)


@frappe.whitelist(allow_guest=True)
def login_with_feishu_code(code):
    """OAuth callback: exchange Feishu auth code for ERPNext session.

    Called by feishu_callback.html after Feishu redirects back with code.

    Args:
        code: OAuth authorization code from Feishu

    Returns:
        dict: {"success": True/False, "message": "...", "redirect_to": "/app"}
    """
    if not code:
        return {"success": False, "message": "缺少授权码"}

    try:
        client = get_client()
        user_info = client.get_user_info(code)
    except Exception as e:
        frappe.log_error(title="Feishu OAuth: token exchange failed", message=str(e))
        return {"success": False, "message": f"飞书认证失败：{str(e)}"}

    feishu_open_id = user_info.get("open_id", "")
    feishu_user_id = user_info.get("user_id", "")
    mobile = user_info.get("mobile", "")
    email = user_info.get("email", "")
    name = user_info.get("name", "")

    if not feishu_open_id:
        return {"success": False, "message": "无法获取飞书用户信息"}

    # User matching: priority A → B → C
    erpnext_user = None
    match_method = None

    # A: already bound by feishu_user_id
    erpnext_user = get_erpnext_user(feishu_open_id)
    if erpnext_user:
        match_method = "feishu_user_id"

    # B: match by mobile (strip +86 prefix)
    if not erpnext_user and mobile:
        user_email = find_user_by_mobile(mobile)
        if user_email:
            erpnext_user = frappe.get_doc("User", user_email)
            link_feishu_user(erpnext_user, feishu_open_id)
            match_method = "mobile"

    # C: match by email
    if not erpnext_user and email:
        user_email = find_user_by_email(email)
        if user_email:
            erpnext_user = frappe.get_doc("User", user_email)
            link_feishu_user(erpnext_user, feishu_open_id)
            match_method = "email"

    if not erpnext_user:
        return {
            "success": False,
            "message": (
                f"飞书用户 {name} 未关联 ERPNext 账号。"
                f"请先在 ERPNext 中设置你的手机号或绑定飞书账号。"
            ),
        }

    # Create login session
    frappe.local.login_manager.login_as(erpnext_user.name)
    frappe.local.login_manager.resume = False

    redirect_to = "/app"

    frappe.db.commit()

    return {
        "success": True,
        "message": f"欢迎 {erpnext_user.full_name or erpnext_user.name}",
        "redirect_to": redirect_to,
        "match_method": match_method,
    }
