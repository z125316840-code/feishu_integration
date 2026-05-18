app_name = "feishu_integration"
app_title = "Feishu Integration"
app_publisher = "ERPNext Custom"
app_description = "Feishu (Lark) integration: OAuth login, Bot, approvals, notifications"
app_email = "admin@example.com"
app_license = "MIT"

# Website routes
website_route_rules = [
    {
        "from_route": "/feishu_login",
        "to_route": "feishu_integration/www/feishu_login.html",
    },
    {
        "from_route": "/feishu_callback",
        "to_route": "feishu_integration/www/feishu_callback.html",
    },
]

# Whitelist methods accessible without login
whitelisted_methods = [
    "feishu_integration.api.auth.login_with_feishu_code",
]

# Document events
doc_events = {
    "Workflow Action": {
        "on_update": "feishu_integration.bridge.workflow_handler.on_workflow_action"
    },
}

# CLI commands
commands = ["feishu_integration.commands"]

# Fixtures (custom fields auto-created on install)
fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [
            ["dt", "=", "User"],
            ["fieldname", "=", "feishu_user_id"],
        ],
    },
]

# JavaScript/CSS to inject
app_include_js = []
app_include_css = []

# DocType classes override (none for now)
override_doctype_class = {}

# Scheduler events (none for now)
scheduler_events = {}

# Permissions
has_permission = {}
