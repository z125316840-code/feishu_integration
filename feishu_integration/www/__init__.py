import frappe


def get_context(context):
    """Provide context for feishu_login.html template rendering."""
    pass


@frappe.whitelist(allow_guest=True)
def get_feishu_login_config():
    """Return Feishu config for the login page JS."""
    settings = frappe.get_single("Feishu Settings")
    redirect_domain = settings.redirect_domain or frappe.utils.get_url()
    return {
        "app_id": settings.app_id,
        "redirect_uri": redirect_domain.rstrip("/"),
    }
