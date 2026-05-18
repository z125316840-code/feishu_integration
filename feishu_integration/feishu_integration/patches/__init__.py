import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def create_custom_fields_patch():
    """Create feishu_user_id custom field on User doctype."""
    custom_fields = {
        "User": [
            {
                "fieldname": "feishu_user_id",
                "fieldtype": "Data",
                "label": "Feishu User ID",
                "insert_after": "mobile_no",
                "unique": 1,
                "read_only": 0,
                "description": "Feishu open_id or user_id for Bot @mention and login mapping",
            }
        ]
    }
    create_custom_fields(custom_fields)
