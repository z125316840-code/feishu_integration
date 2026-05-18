import frappe
from frappe.model.document import Document


class FeishuSettings(Document):
    def validate(self):
        if not self.redirect_domain:
            self.redirect_domain = frappe.utils.get_url()


@frappe.whitelist()
def get_settings():
    """Return Feishu Settings as dict, used by frontend and bridge."""
    doc = frappe.get_single("Feishu Settings")
    return {
        "app_id": doc.app_id,
        "app_secret": doc.get_password("app_secret"),
        "redirect_domain": doc.redirect_domain or frappe.utils.get_url(),
        "bot_name": doc.bot_name,
        "enabled": doc.enabled,
        "enable_nlp": doc.enable_nlp,
        "llm_api_key": doc.get_password("llm_api_key"),
        "llm_endpoint": doc.llm_endpoint,
        "llm_model": doc.llm_model,
    }
