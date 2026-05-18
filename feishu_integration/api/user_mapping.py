import frappe


def get_erpnext_user(feishu_open_id):
    """Find ERPNext User by feishu_user_id.

    Returns frappe.core.doctype.user.user.User or None.
    """
    user_id = frappe.db.get_value(
        "User", {"feishu_user_id": feishu_open_id}, "name"
    )
    if user_id:
        return frappe.get_doc("User", user_id)
    return None


def get_feishu_user_id(erpnext_user):
    """Get feishu_user_id from an ERPNext User string or doc.

    Args:
        erpnext_user: User email string, User doc, or User name.
    Returns: feishu_user_id string or None.
    """
    if hasattr(erpnext_user, "get"):
        fid = erpnext_user.get("feishu_user_id")
        if fid:
            return fid
        email = erpnext_user.get("name") or erpnext_user.get("email")
    elif isinstance(erpnext_user, str):
        email = erpnext_user
    else:
        return None

    if not email:
        return None

    return frappe.db.get_value("User", email, "feishu_user_id")


def link_feishu_user(erpnext_user, feishu_open_id):
    """Bind feishu_open_id to an ERPNext User. Saves the User doc."""
    if hasattr(erpnext_user, "db_set"):
        erpnext_user.db_set("feishu_user_id", feishu_open_id)
    else:
        frappe.db.set_value("User", erpnext_user, "feishu_user_id", feishu_open_id)


def find_user_by_mobile(mobile):
    """Find ERPNext User by mobile_no (auto-strips +86 prefix).

    Returns user name (email) or None.
    """
    if not mobile:
        return None
    mobile = mobile.lstrip("+86").lstrip("86").strip()
    return frappe.db.get_value("User", {"mobile_no": mobile}, "name")


def find_user_by_email(email):
    """Find ERPNext User by email.

    Returns user name (email) or None.
    """
    if not email:
        return None
    return frappe.db.get_value("User", email, "name")
