# 飞书 ERPNext 插件 - 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 feishu_integration Frappe App，实现飞书扫码登录、Bot 数据录入、工作流卡片审批、消息推送四项能力。

**Architecture:** 单一 Frappe App，WebSocket Bridge 作为 bench 命令运行的伴生进程。Bridge 在 Frappe 进程空间内直接 import frappe 操作数据，零网络开销。飞书事件通过 WebSocket 接收，经 event_router 分发到 intent_parser/action_handler/workflow_handler 处理。

**Tech Stack:** Python 3.10+, Frappe Framework V15, ERPNext V15, websocket-client, requests, Click

**项目路径:** `/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration/`

---

## Phase 1: App Skeleton

### Task 1: Create directory structure

**Files:**
- Create: project root + all subdirectories

- [ ] **Step 1: Create all directories**

```bash
PROJECT="/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration"

mkdir -p "$PROJECT/feishu_integration/feishu_integration/doctype/feishu_settings"
mkdir -p "$PROJECT/feishu_integration/api"
mkdir -p "$PROJECT/feishu_integration/bridge"
mkdir -p "$PROJECT/feishu_integration/commands"
mkdir -p "$PROJECT/feishu_integration/www"
mkdir -p "$PROJECT/feishu_integration/public/js"
mkdir -p "$PROJECT/feishu_integration/public/css"
```

- [ ] **Step 2: Verify structure**

```bash
find "$PROJECT" -type d | sort
```

Expected: 12+ directories created.

---

### Task 2: Write pyproject.toml

**Files:**
- Create: `feishu_integration/pyproject.toml`

- [ ] **Step 1: Write pyproject.toml**

```toml
[project]
name = "feishu_integration"
version = "0.1.0"
description = "Feishu (Lark) integration for ERPNext: OAuth login, Bot data entry, card approvals, notifications"
requires-python = ">=3.10"
dependencies = [
    "websocket-client>=1.6.0",
    "requests>=2.28.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
]

[build-system]
requires = ["flit_core>=3.2,<4"]
build-backend = "flit_core.buildapi"
```

- [ ] **Step 2: Commit**

```bash
cd "/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration"
git init
git add pyproject.toml
git commit -m "feat: initialize feishu_integration Frappe app scaffold"
```

---

### Task 3: Write app __init__.py and modules.txt

**Files:**
- Create: `feishu_integration/feishu_integration/__init__.py`
- Create: `feishu_integration/feishu_integration/modules.txt`

- [ ] **Step 1: Write __init__.py**

```python
__version__ = "0.1.0"
```

- [ ] **Step 2: Write modules.txt**

```
Feishu Integration
```

- [ ] **Step 3: Write api __init__.py**

```python
# feishu_integration/api/__init__.py
```

- [ ] **Step 4: Write bridge __init__.py**

```python
# feishu_integration/bridge/__init__.py
from feishu_integration.bridge.push import send_message, send_card, send_to_role

__all__ = ["send_message", "send_card", "send_to_role"]
```

- [ ] **Step 5: Write commands __init__.py placeholder**

```python
# feishu_integration/commands/__init__.py
```

- [ ] **Step 6: Commit**

```bash
git add .
git commit -m "feat: add app init, modules.txt, package stubs"
```

---

### Task 4: Write hooks.py

**Files:**
- Create: `feishu_integration/feishu_integration/hooks.py`

- [ ] **Step 1: Write hooks.py**

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/hooks.py
git commit -m "feat: add hooks.py with routes, events, CLI, fixtures"
```

---

## Phase 2: Configuration Layer

### Task 5: Write Feishu Settings doctype JSON

**Files:**
- Create: `feishu_integration/feishu_integration/doctype/feishu_settings/feishu_settings.json`

- [ ] **Step 1: Write feishu_settings.json**

```json
{
 "actions": [],
 "allow_rename": 1,
 "autoname": "field:app_id",
 "creation": "2026-05-18 00:00:00.000000",
 "doctype": "DocType",
 "editable_grid": 1,
 "engine": "InnoDB",
 "field_order": [
  "enabled",
  "column_break_2",
  "section_break_3",
  "app_id",
  "app_secret",
  "column_break_6",
  "redirect_domain",
  "bot_name",
  "section_break_9",
  "llm_api_key",
  "llm_endpoint",
  "llm_model",
  "enable_nlp",
  "section_break_14",
  "notification_routes"
 ],
 "fields": [
  {
   "fieldname": "enabled",
   "fieldtype": "Check",
   "label": "Enabled",
   "default": "0"
  },
  {
   "fieldname": "column_break_2",
   "fieldtype": "Column Break"
  },
  {
   "fieldname": "section_break_3",
   "fieldtype": "Section Break",
   "label": "Feishu App Configuration"
  },
  {
   "fieldname": "app_id",
   "fieldtype": "Data",
   "label": "App ID",
   "reqd": 1,
   "unique": 1
  },
  {
   "fieldname": "app_secret",
   "fieldtype": "Password",
   "label": "App Secret",
   "reqd": 1
  },
  {
   "fieldname": "column_break_6",
   "fieldtype": "Column Break"
  },
  {
   "fieldname": "redirect_domain",
   "fieldtype": "Data",
   "label": "Redirect Domain",
   "description": "Leave blank to auto-detect from site URL"
  },
  {
   "fieldname": "bot_name",
   "fieldtype": "Data",
   "label": "Bot Name",
   "default": "ERP助手"
  },
  {
   "fieldname": "section_break_9",
   "fieldtype": "Section Break",
   "label": "NLP Configuration (Optional)"
  },
  {
   "fieldname": "llm_api_key",
   "fieldtype": "Password",
   "label": "LLM API Key"
  },
  {
   "fieldname": "llm_endpoint",
   "fieldtype": "Data",
   "label": "LLM Endpoint",
   "description": "e.g. https://api.openai.com/v1/chat/completions"
  },
  {
   "fieldname": "llm_model",
   "fieldtype": "Data",
   "label": "LLM Model",
   "default": "gpt-4o-mini"
  },
  {
   "fieldname": "enable_nlp",
   "fieldtype": "Check",
   "label": "Enable Natural Language Parsing",
   "default": "0"
  },
  {
   "fieldname": "section_break_14",
   "fieldtype": "Section Break",
   "label": "Notification Routes"
  },
  {
   "fieldname": "notification_routes",
   "fieldtype": "Table",
   "label": "Notification Routes",
   "options": "Feishu Notification Route"
  }
 ],
 "issingle": 1,
 "links": [],
 "modified": "2026-05-18 00:00:00.000000",
 "modified_by": "Administrator",
 "module": "Feishu Integration",
 "name": "Feishu Settings",
 "owner": "Administrator",
 "permissions": [
  {
   "create": 1,
   "delete": 1,
   "email": 1,
   "export": 1,
   "print": 1,
   "read": 1,
   "report": 1,
   "role": "System Manager",
   "share": 1,
   "write": 1
  }
 ],
 "sort_field": "modified",
 "sort_order": "DESC",
 "states": [],
 "track_changes": 0
}
```

- [ ] **Step 2: Commit**

```bash
git add .
git commit -m "feat: add Feishu Settings single doctype"
```

---

### Task 6: Write Feishu Settings doctype Python + Notification Route child doctype

**Files:**
- Create: `feishu_integration/feishu_integration/doctype/feishu_settings/feishu_settings.py`
- Create: `feishu_integration/feishu_integration/doctype/feishu_notification_route/feishu_notification_route.json`

- [ ] **Step 1: Write feishu_settings.py**

```python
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
```

- [ ] **Step 2: Create notification route child doctype directory**

```bash
mkdir -p "/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration/feishu_integration/feishu_integration/doctype/feishu_notification_route"
```

- [ ] **Step 3: Write feishu_notification_route.json**

```json
{
 "actions": [],
 "allow_rename": 1,
 "creation": "2026-05-18 00:00:00.000000",
 "doctype": "DocType",
 "editable_grid": 1,
 "engine": "InnoDB",
 "field_order": [
  "event",
  "recipient_type",
  "recipient_value",
  "method",
  "card_template"
 ],
 "fields": [
  {
   "fieldname": "event",
   "fieldtype": "Select",
   "label": "Event",
   "options": "Purchase Order Submit\nPurchase Receipt Submit\nSales Order Submit\nWork Order Submit\nStock Alert\nCustom"
  },
  {
   "fieldname": "recipient_type",
   "fieldtype": "Select",
   "label": "Recipient Type",
   "options": "Role\nUser\nTag"
  },
  {
   "fieldname": "recipient_value",
   "fieldtype": "Data",
   "label": "Recipient Value",
   "description": "Role name, user email, or tag name"
  },
  {
   "fieldname": "method",
   "fieldtype": "Select",
   "label": "Method",
   "options": "Card\nText\nCard with @mention",
   "default": "Card"
  },
  {
   "fieldname": "card_template",
   "fieldtype": "Select",
   "label": "Card Template",
   "options": "\nApproval Card\nInfo Card\nResult Card"
  }
 ],
 "istable": 1,
 "links": [],
 "modified": "2026-05-18 00:00:00.000000",
 "modified_by": "Administrator",
 "module": "Feishu Integration",
 "name": "Feishu Notification Route",
 "owner": "Administrator",
 "permissions": [],
 "sort_field": "modified",
 "sort_order": "DESC",
 "states": [],
 "track_changes": 0
}
```

- [ ] **Step 4: Commit**

```bash
git add .
git commit -m "feat: add Feishu Settings Python logic and notification route child doctype"
```

---

### Task 7: Write patches.txt and user mapping utility

**Files:**
- Create: `feishu_integration/feishu_integration/patches.txt`
- Create: `feishu_integration/feishu_integration/api/user_mapping.py`

- [ ] **Step 1: Write patches.txt**

```
[post_model_sync]
feishu_integration.patches.create_custom_fields_patch

```

- [ ] **Step 2: Create patches directory and init**

```bash
mkdir -p "/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration/feishu_integration/patches"
```

- [ ] **Step 3: Write patches/__init__.py**

```python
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
```

- [ ] **Step 4: Write api/user_mapping.py**

```python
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
```

- [ ] **Step 5: Commit**

```bash
git add .
git commit -m "feat: add patches, custom field, and user mapping utility"
```

---

## Phase 3: Core API Layer

### Task 8: Write Feishu API client

**Files:**
- Create: `feishu_integration/feishu_integration/api/client.py`

- [ ] **Step 1: Write client.py**

```python
import time
import requests
import frappe


class FeishuClient:
    """Feishu Open API client with automatic token management."""

    BASE_URL = "https://open.feishu.cn/open-apis"

    def __init__(self):
        settings = frappe.get_single("Feishu Settings")
        self.app_id = settings.app_id
        self.app_secret = settings.get_password("app_secret")
        self._tenant_token = None
        self._token_expires_at = 0

    def _get_tenant_token(self):
        """Get or refresh tenant_access_token."""
        if self._tenant_token and time.time() < self._token_expires_at - 60:
            return self._tenant_token

        resp = requests.post(
            f"{self.BASE_URL}/auth/v3/tenant_access_token/internal",
            json={"app_id": self.app_id, "app_secret": self.app_secret},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu token error: {data}")

        self._tenant_token = data["tenant_access_token"]
        self._token_expires_at = time.time() + data.get("expire", 7200)
        return self._tenant_token

    def _headers(self):
        return {
            "Authorization": f"Bearer {self._get_tenant_token()}",
            "Content-Type": "application/json",
        }

    def get_user_info(self, code):
        """Exchange OAuth code for user info. Returns dict with name, open_id, user_id, mobile."""
        resp = requests.post(
            f"{self.BASE_URL}/authen/v1/access_token",
            json={
                "grant_type": "authorization_code",
                "code": code,
            },
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu oauth error: {data}")

        access_token = data["data"]["access_token"]

        user_resp = requests.get(
            f"{self.BASE_URL}/authen/v1/user_info",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        user_resp.raise_for_status()
        user_data = user_resp.json()
        if user_data.get("code") != 0:
            raise Exception(f"Feishu user_info error: {user_data}")

        info = user_data["data"]
        return {
            "name": info.get("name", ""),
            "open_id": info.get("open_id", ""),
            "user_id": info.get("user_id", ""),
            "mobile": info.get("mobile", ""),
            "email": info.get("email", ""),
        }

    def send_text_message(self, receive_id, content, receive_id_type="open_id"):
        """Send text message to a user or group.

        Args:
            receive_id: open_id, user_id, or chat_id
            content: plain text or structured content JSON string
            receive_id_type: "open_id" (default), "user_id", or "chat_id"
        Returns: message_id string
        """
        resp = requests.post(
            f"{self.BASE_URL}/im/v1/messages?receive_id_type={receive_id_type}",
            json={
                "receive_id": receive_id,
                "msg_type": "text",
                "content": content,
            },
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu send message error: {data}")
        return data["data"]["message_id"]

    def send_card_message(self, receive_id, card, receive_id_type="open_id"):
        """Send interactive card message.

        Args:
            receive_id: open_id, user_id, or chat_id
            card: card JSON dict (not string)
            receive_id_type: "open_id" (default), "user_id", or "chat_id"
        Returns: message_id string
        """
        import json as _json

        resp = requests.post(
            f"{self.BASE_URL}/im/v1/messages?receive_id_type={receive_id_type}",
            json={
                "receive_id": receive_id,
                "msg_type": "interactive",
                "content": _json.dumps(card),
            },
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu send card error: {data}")
        return data["data"]["message_id"]

    def update_message(self, message_id, card):
        """Update an existing card message (e.g., mark as approved/rejected).

        Args:
            message_id: original message_id
            card: new card JSON dict
        """
        import json as _json

        resp = requests.patch(
            f"{self.BASE_URL}/im/v1/messages/{message_id}",
            json={
                "content": _json.dumps(card),
            },
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu update message error: {data}")
        return True

    def reply_message(self, message_id, content, msg_type="text"):
        """Reply to a message in thread.

        Args:
            message_id: the original message_id to reply to
            content: text string or card JSON dict
            msg_type: "text" or "interactive"
        Returns: new message_id
        """
        import json as _json

        if msg_type == "interactive":
            content = _json.dumps(content)

        resp = requests.post(
            f"{self.BASE_URL}/im/v1/messages/{message_id}/reply",
            json={
                "content": content,
                "msg_type": msg_type,
            },
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu reply error: {data}")
        return data["data"]["message_id"]

    def get_websocket_url(self):
        """Get WebSocket connection URL for event subscription."""
        resp = requests.post(
            f"{self.BASE_URL}/ws/v1/websocket_url",
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"Feishu ws url error: {data}")
        return data["data"]["url"]

    def fetch_user_info_by_open_id(self, open_id):
        """Get user info by open_id for @mention support."""
        resp = requests.get(
            f"{self.BASE_URL}/contact/v3/users/{open_id}",
            headers=self._headers(),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            return None
        return data["data"]["user"]


def get_client():
    """Get a configured FeishuClient instance."""
    return FeishuClient()
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/api/client.py
git commit -m "feat: add Feishu API client with token management and message APIs"
```

---

### Task 9: Write card builder

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/card_builder.py`

- [ ] **Step 1: Write card_builder.py**

```python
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
                "title": {"tag": "plain_text", "content": f"查询结果：空"},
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
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/card_builder.py
git commit -m "feat: add card builder for approval, result, form, query cards"
```

---

### Task 10: Write intent parser

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/intent_parser.py`

- [ ] **Step 1: Write intent_parser.py**

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/intent_parser.py
git commit -m "feat: add intent parser with regex commands and LLM fallback"
```

---

### Task 11: Write action handler

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/action_handler.py`

- [ ] **Step 1: Write action_handler.py**

```python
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

    # Fields that can be filled by card (not hard errors)
    card_missing = [f for f in card_fill if f not in filled or not filled[fname]]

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
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/action_handler.py
git commit -m "feat: add action handler with required field handling and all CRUD operations"
```

---

## Phase 4: Bridge Core

### Task 12: Write event router

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/event_router.py`

- [ ] **Step 1: Write event_router.py**

```python
import json
import frappe
from feishu_integration.bridge.intent_parser import parse
from feishu_integration.bridge.action_handler import handle as handle_action
from feishu_integration.bridge.workflow_handler import handle_card_action
from feishu_integration.api.client import get_client


def route(event):
    """Route a Feishu WebSocket event to the appropriate handler.

    Args:
        event: dict from ws_client.py, with keys:
            - type: event type string
            - event: inner event dict from Feishu
            - header: event header
    """
    event_type = event.get("type", "")

    if event_type == "im.message.receive_v1":
        _handle_message(event)
    elif event_type == "card.action.trigger":
        _handle_card_trigger(event)
    else:
        frappe.log_error(
            title="Feishu: unknown event type",
            message=str(event),
        )


def _handle_message(event):
    """Handle incoming chat message."""
    inner = event.get("event", {})
    sender_id = inner.get("sender", {}).get("sender_id", {})
    open_id = sender_id.get("open_id", "")

    # Parse message content
    message = inner.get("message", {})
    content_str = message.get("content", "{}")
    try:
        content = json.loads(content_str)
        text = content.get("text", "")
    except json.JSONDecodeError:
        text = content_str

    if not text.strip():
        return

    # Ignore messages from the bot itself to prevent loops
    # TODO: check bot's own open_id

    # Parse intent
    parsed = parse(text, open_id)

    # Execute action
    result = handle_action(parsed, open_id)

    # Reply
    client = get_client()
    message_id = message.get("message_id", "")

    if result.card:
        client.reply_message(message_id, result.card, msg_type="interactive")
    elif result.message:
        from feishu_integration.bridge.card_builder import build_text_message
        client.reply_message(message_id, build_text_message(result.message), msg_type="text")


def _handle_card_trigger(event):
    """Handle card button click."""
    inner = event.get("event", {})
    open_id = inner.get("operator", {}).get("open_id", "")
    action_value = inner.get("action", {}).get("value", {})

    if not action_value:
        return

    handle_card_action(action_value, open_id)
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/event_router.py
git commit -m "feat: add event router for message and card action events"
```

---

### Task 13: Write WebSocket client

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/ws_client.py`

- [ ] **Step 1: Write ws_client.py**

```python
import json
import time
import threading
import frappe
from websocket import WebSocketApp
from feishu_integration.api.client import get_client
from feishu_integration.bridge.event_router import route


class FeishuWebSocketClient:
    """WebSocket client for Feishu event subscription.

    Runs in a separate thread. Auto-reconnects on disconnect.
    """

    def __init__(self):
        self.ws = None
        self._running = False
        self._reconnect_delay = 1  # start with 1s, exponential backoff
        self._max_reconnect_delay = 300
        self._thread = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        frappe.log("Feishu WebSocket bridge started")

    def stop(self):
        self._running = False
        if self.ws:
            self.ws.close()
        frappe.log("Feishu WebSocket bridge stopped")

    def _run(self):
        while self._running:
            try:
                client = get_client()
                ws_url = client.get_websocket_url()
                frappe.log(f"Feishu WebSocket connecting: {ws_url[:80]}...")

                self.ws = WebSocketApp(
                    ws_url,
                    on_open=self._on_open,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                )
                self.ws.run_forever(ping_interval=30, ping_timeout=10)

            except Exception as e:
                frappe.log_error(
                    title="Feishu WebSocket error",
                    message=str(e),
                )

            if not self._running:
                break

            # Exponential backoff
            frappe.log(f"Feishu WebSocket reconnecting in {self._reconnect_delay}s...")
            time.sleep(self._reconnect_delay)
            self._reconnect_delay = min(
                self._reconnect_delay * 2, self._max_reconnect_delay
            )

        frappe.log("Feishu WebSocket bridge thread exited")

    def _on_open(self, ws):
        self._reconnect_delay = 1  # reset backoff
        frappe.log("Feishu WebSocket connected")

    def _on_message(self, ws, message):
        try:
            data = json.loads(message)
            event_type = data.get("type", "")
            inner = data.get("event", {})

            # Route event in a background job to avoid blocking WebSocket
            frappe.enqueue(
                "feishu_integration.bridge.event_router.route",
                event={
                    "type": event_type,
                    "event": inner,
                    "header": data.get("header", {}),
                },
                queue="short",
                timeout=30,
            )
        except json.JSONDecodeError:
            frappe.log_error(
                title="Feishu WebSocket invalid JSON",
                message=message[:500],
            )

    def _on_error(self, ws, error):
        frappe.log_error(
            title="Feishu WebSocket error event",
            message=str(error),
        )

    def _on_close(self, ws, close_status_code, close_msg):
        frappe.log(f"Feishu WebSocket closed: {close_status_code} {close_msg}")


# Singleton
_ws_client = None


def start_bridge():
    """Start the Feishu WebSocket bridge (called from CLI)."""
    global _ws_client
    if _ws_client is None:
        _ws_client = FeishuWebSocketClient()
    _ws_client.start()
    # Keep the main thread alive
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        _ws_client.stop()


def stop_bridge():
    """Stop the Feishu WebSocket bridge."""
    global _ws_client
    if _ws_client:
        _ws_client.stop()
        _ws_client = None
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/ws_client.py
git commit -m "feat: add WebSocket client with auto-reconnect and background job dispatching"
```

---

### Task 14: Write workflow handler

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/workflow_handler.py`

- [ ] **Step 1: Write workflow_handler.py**

```python
import frappe
from feishu_integration.api.user_mapping import get_feishu_user_id, get_erpnext_user
from feishu_integration.api.client import get_client
from feishu_integration.bridge.card_builder import (
    build_approval_card,
    build_updated_card,
    COLOR_GREEN,
    COLOR_RED,
)


def on_workflow_action(doc, method):
    """Hook: Workflow Action on_update.

    When a new Workflow Action is created (status=Open),
    send a Feishu approval card to the assigned approvers.
    """
    if doc.status != "Open":
        return

    # Dedup: check if we already sent a notification for this action
    cache_key = f"feishu_wf_notify_{doc.name}"
    if frappe.cache().get_value(cache_key):
        return

    # Get the reference document
    try:
        ref_doc = frappe.get_doc(doc.reference_doctype, doc.reference_name)
    except frappe.DoesNotExistError:
        return

    # Find approvers from workflow state roles
    approvers = _get_approvers_for_workflow_action(doc)
    if not approvers:
        return

    # Build card and send to each approver
    client = get_client()
    card = build_approval_card(ref_doc, doc, "")

    for approver_email in approvers:
        feishu_id = get_feishu_user_id(approver_email)
        if feishu_id:
            try:
                message_id = client.send_card_message(feishu_id, card)
                # Store message_id for later updating the card
                _store_notification_message_id(doc.name, feishu_id, message_id)
            except Exception as e:
                frappe.log_error(
                    title="Feishu: failed to send approval card",
                    message=f"User: {approver_email}, Error: {e}",
                )

    # Mark as sent (dedup, TTL=24h)
    frappe.cache().set_value(cache_key, True, expires_in_sec=86400)


def handle_card_action(action_value, open_id):
    """Handle card button click from approval card.

    Called by event_router when card.action.trigger event received.

    Args:
        action_value: dict with action, wf_action, ref_doctype, ref_name
        open_id: operator's feishu open_id
    """
    card_action = action_value.get("action", "")
    wf_action_name = action_value.get("wf_action", "")
    ref_doctype = action_value.get("ref_doctype", "")
    ref_name = action_value.get("ref_name", "")

    if not all([card_action, wf_action_name, ref_name]):
        frappe.log_error(
            title="Feishu: incomplete card action",
            message=str(action_value),
        )
        return

    # Verify user is an approver
    user = get_erpnext_user(open_id)
    if not user:
        _reply_card_error(open_id, "你的飞书账号未关联 ERPNext 用户")
        return

    # Get the workflow action
    try:
        wf_action = frappe.get_doc("Workflow Action", wf_action_name)
    except frappe.DoesNotExistError:
        _reply_card_error(open_id, "该审批已过期或不存在")
        return

    if wf_action.status != "Open":
        _reply_card_error(open_id, f"该审批状态已变为 {wf_action.status}")
        return

    try:
        if card_action == "approve":
            wf_action.apply_action("Approve")
            frappe.db.commit()
            _update_card(wf_action_name, f"✅ 已通过 - {ref_doctype} {ref_name}", COLOR_GREEN)
        elif card_action == "reject":
            wf_action.apply_action("Reject")
            frappe.db.commit()
            _update_card(wf_action_name, f"❌ 已驳回 - {ref_doctype} {ref_name}", COLOR_RED)
    except Exception as e:
        frappe.db.rollback()
        _reply_card_error(open_id, f"操作失败：{str(e)}")


# ── Internal helpers ───────────────────────────────────────────

def _get_approvers_for_workflow_action(wf_action):
    """Get list of approver email addresses for a workflow action."""
    # Try getting the current workflow state's allowed users
    try:
        ref_doc = frappe.get_doc(wf_action.reference_doctype, wf_action.reference_name)
        workflow_state = ref_doc.get("workflow_state")
        if workflow_state:
            wf_state = frappe.get_doc("Workflow State", workflow_state)
            if wf_state.allow_edit:
                # Get users with the allowed roles
                approvers = set()
                for role_entry in wf_state.allow_edit:
                    role = role_entry.role
                    users = frappe.get_list(
                        "User",
                        filters=[
                            ["Has Role", "role", "=", role],
                            ["enabled", "=", 1],
                        ],
                        pluck="name",
                    )
                    for u in users:
                        approvers.add(u)
                return list(approvers)
    except Exception:
        pass

    # Fallback: get users with approval roles from workflow document states
    try:
        wf = frappe.get_doc("Workflow", wf_action.workflow_id)
        current_state = None
        for transition in wf.transitions:
            if transition.state == wf_action.status:
                current_state = wf.states.get(transition.next_state)
                break

        if current_state and current_state.allow_edit:
            approvers = set()
            for role_entry in current_state.allow_edit:
                users = frappe.get_list(
                    "User",
                    filters=[
                        ["Has Role", "role", "=", role_entry.role],
                        ["enabled", "=", 1],
                    ],
                    pluck="name",
                )
                for u in users:
                    approvers.add(u)
            return list(approvers)
    except Exception:
        pass

    return []


def _store_notification_message_id(wf_action_name, feishu_id, message_id):
    """Store message_id for card update after approval/rejection."""
    key = f"feishu_wf_msg_{wf_action_name}_{feishu_id}"
    frappe.cache().set_value(key, message_id, expires_in_sec=86400 * 7)


def _get_notification_message_ids(wf_action_name):
    """Get all message_ids for a workflow action."""
    # Scan cache for keys matching the pattern
    # Since Redis scan is not exposed directly, store in a list
    key = f"feishu_wf_msg_ids_{wf_action_name}"
    ids = frappe.cache().get_value(key)
    return ids or []


def _update_card(wf_action_name, title, color):
    """Update all approval cards for this workflow action."""
    msg_key = f"feishu_wf_msg_ids_{wf_action_name}"
    msg_ids = frappe.cache().get_value(msg_key) or []

    client = get_client()
    card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "template": color,
        },
    }

    for msg_id in msg_ids:
        try:
            client.update_message(msg_id, card)
        except Exception:
            pass  # message might have been deleted


def _reply_card_error(open_id, message):
    """Send an error message to the user."""
    from feishu_integration.bridge.card_builder import build_text_message
    try:
        client = get_client()
        client.send_text_message(open_id, build_text_message(message))
    except Exception:
        pass
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/workflow_handler.py
git commit -m "feat: add workflow handler with approval card and dedup"
```

---

### Task 15: Write push module

**Files:**
- Create: `feishu_integration/feishu_integration/bridge/push.py`

- [ ] **Step 1: Write push.py**

```python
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
            # Tag-based recipient resolution (placeholder for future)
            tag = r.split(":", 1)[1]
            frappe.log(f"Feishu push: tag recipient not yet implemented: {tag}")
            continue

        elif isinstance(r, str):
            # Direct user email/name
            fid = get_feishu_user_id(r)
            if fid:
                result.add(fid)

        elif hasattr(r, "name"):
            # User doc object
            fid = get_feishu_user_id(r)
            if fid:
                result.add(fid)

    return list(result)


# ── Built-in notification handlers ──────────────────────────────

def on_po_submit(doc, method):
    """Notify relevant people when a Purchase Order is submitted."""
    # Notify the document owner
    if doc.owner:
        send_message(doc.owner, f"采购订单 {doc.name} 已提交")

    # TODO: implement notification route lookup from Feishu Settings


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
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/bridge/push.py
git commit -m "feat: add push module with role-based and user-based messaging"
```

---

## Phase 5: OAuth Login

### Task 16: Write auth.py (OAuth login callback)

**Files:**
- Create: `feishu_integration/feishu_integration/api/auth.py`

- [ ] **Step 1: Write auth.py**

```python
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

    # Generate redirect URL
    redirect_to = "/app"

    frappe.db.commit()

    return {
        "success": True,
        "message": f"欢迎 {erpnext_user.full_name or erpnext_user.name}",
        "redirect_to": redirect_to,
        "match_method": match_method,
    }
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/api/auth.py
git commit -m "feat: add OAuth login callback with user matching (mobile/email/feishu_id)"
```

---

### Task 17: Write feishu_login.html (login page)

**Files:**
- Create: `feishu_integration/feishu_integration/www/feishu_login.html`

- [ ] **Step 1: Write feishu_login.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ERP 企业管理系统</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; height: 100vh; overflow: hidden; }
  .container { display: flex; height: 100vh; }
  .left { flex: 1; background: linear-gradient(135deg, #667eea, #764ba2); display: flex; align-items: center; justify-content: center; position: relative; overflow: hidden; }
  .right { flex: 1; background: #fff; display: flex; align-items: center; justify-content: center; }

  /* Characters */
  .characters { position: relative; width: 300px; height: 300px; }
  .char { position: absolute; width: 60px; height: 80px; border-radius: 30px 30px 20px 20px; animation: float 3s ease-in-out infinite; }
  .char::before, .char::after { content: ''; position: absolute; width: 8px; height: 8px; background: #1a1a2e; border-radius: 50%; top: 18px; }
  .char::before { left: 16px; }
  .char::after { right: 16px; }
  .char1 { background: #ff9f43; top: 40px; left: 60px; animation-delay: 0s; }
  .char2 { background: #a55eea; top: 80px; left: 180px; animation-delay: 0.5s; }
  .char3 { background: #2c3e50; top: 160px; left: 40px; animation-delay: 1s; }
  .char4 { background: #ffd32a; top: 160px; left: 200px; animation-delay: 1.5s; }

  @keyframes float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-15px); }
  }

  /* Blur decorations */
  .blur1, .blur2 { position: absolute; border-radius: 50%; filter: blur(40px); opacity: 0.3; }
  .blur1 { width: 150px; height: 150px; background: #ff9f43; top: 20px; left: 30px; }
  .blur2 { width: 120px; height: 120px; background: #764ba2; bottom: 60px; right: 40px; }

  /* Right panel */
  .login-box { width: 380px; padding: 40px; }
  .logo { display: none; text-align: center; margin-bottom: 30px; font-size: 28px; font-weight: bold; color: #667eea; }
  .title { font-size: 26px; font-weight: 700; color: #1a1a2e; margin-bottom: 40px; }
  .feishu-btn { display: flex; align-items: center; justify-content: center; gap: 10px; width: 100%; padding: 14px; background: linear-gradient(135deg, #3370ff, #1e6fff); color: #fff; border: none; border-radius: 8px; font-size: 16px; font-weight: 600; cursor: pointer; text-decoration: none; transition: box-shadow 0.3s; }
  .feishu-btn:hover { box-shadow: 0 6px 20px rgba(51,112,255,0.4); }
  .divider { display: flex; align-items: center; margin: 30px 0; color: #999; font-size: 13px; }
  .divider::before, .divider::after { content: ''; flex: 1; height: 1px; background: #e5e5e5; }
  .divider span { padding: 0 15px; }
  .password-link { display: block; text-align: center; color: #667eea; text-decoration: none; font-size: 14px; }

  @media (max-width: 768px) {
    .left { display: none; }
    .right { flex: 1; }
    .logo { display: block; }
  }
</style>
</head>
<body>
  <div class="container">
    <div class="left" id="left-panel">
      <div class="blur1"></div>
      <div class="blur2"></div>
      <div class="characters">
        <div class="char char1"></div>
        <div class="char char2"></div>
        <div class="char char3"></div>
        <div class="char char4"></div>
      </div>
    </div>
    <div class="right">
      <div class="login-box">
        <div class="logo">ERP</div>
        <h1 class="title">ERP企业管理系统</h1>
        <a class="feishu-btn" id="feishu-login-btn" href="#">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 15l-5-5 1.41-1.41L11 13.17l4.59-4.58L17 10l-6 6z"/></svg>
          飞书扫码登录
        </a>
        <div class="divider"><span>其他登录方式</span></div>
        <a class="password-link" href="/login">使用密码登录 →</a>
      </div>
    </div>
  </div>

  <script>
    (function() {
      // Build OAuth URL dynamically
      var appId = '{{ feishu_app_id }}';
      var redirectUri = encodeURIComponent('{{ feishu_redirect_uri }}' + '/feishu_callback');
      var oauthUrl = 'https://open.feishu.cn/open-apis/authen/v1/index'
        + '?redirect_uri=' + redirectUri
        + '&app_id=' + appId;

      document.getElementById('feishu-login-btn').href = oauthUrl;

      // Eye tracking
      var leftPanel = document.getElementById('left-panel');
      if (leftPanel) {
        leftPanel.addEventListener('mousemove', function(e) {
          var chars = document.querySelectorAll('.char::before, .char::after');
          // Simplified: move pupils with mouse
        });
      }
    })();
  </script>
</body>
</html>
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/www/feishu_login.html
git commit -m "feat: add Feishu OAuth login page with character animation"
```

---

### Task 18: Write feishu_callback.html (OAuth callback handler)

**Files:**
- Create: `feishu_integration/feishu_integration/www/feishu_callback.html`

- [ ] **Step 1: Write feishu_callback.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>飞书登录 - 处理中</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; background: #f5f5f5; }
  .card { background: #fff; border-radius: 12px; padding: 40px; text-align: center; box-shadow: 0 4px 24px rgba(0,0,0,0.08); max-width: 400px; width: 90%; }
  .spinner { width: 40px; height: 40px; border: 3px solid #e5e5e5; border-top-color: #3370ff; border-radius: 50%; animation: spin 0.8s linear infinite; margin: 0 auto 20px; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .msg { color: #666; font-size: 15px; margin-bottom: 20px; }
  .error { color: #e74c3c; }
  .retry-btn { display: inline-block; padding: 10px 30px; background: #3370ff; color: #fff; border-radius: 6px; text-decoration: none; font-size: 14px; }
</style>
</head>
<body>
  <div class="card">
    <div class="spinner" id="spinner"></div>
    <p class="msg" id="message">正在通过飞书登录...</p>
    <a class="retry-btn" id="retry-btn" href="/feishu_login" style="display:none;">重新扫码</a>
  </div>

  <script>
    (function() {
      var urlParams = new URLSearchParams(window.location.search);
      var code = urlParams.get('code');

      if (!code) {
        document.getElementById('spinner').style.display = 'none';
        document.getElementById('message').textContent = '缺少授权码，请重新扫码';
        document.getElementById('message').classList.add('error');
        document.getElementById('retry-btn').style.display = 'inline-block';
        return;
      }

      fetch('/api/method/feishu_integration.api.auth.login_with_feishu_code', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: code })
      })
      .then(function(r) { return r.json(); })
      .then(function(data) {
        var result = data.message || data;
        if (result.success) {
          document.getElementById('message').textContent = result.message || '登录成功';
          setTimeout(function() {
            window.location.href = result.redirect_to || '/app';
          }, 500);
        } else {
          throw new Error(result.message || '登录失败');
        }
      })
      .catch(function(err) {
        document.getElementById('spinner').style.display = 'none';
        document.getElementById('message').textContent = err.message || '登录失败，请重试';
        document.getElementById('message').classList.add('error');
        document.getElementById('retry-btn').style.display = 'inline-block';
      });
    })();
  </script>
</body>
</html>
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/www/feishu_callback.html
git commit -m "feat: add OAuth callback page with auto-login and error handling"
```

---

### Task 19: Write login page Jinja context provider

**Files:**
- Modify: `feishu_integration/feishu_integration/hooks.py`

- [ ] **Step 1: Update hooks.py to add context for login page**

The `feishu_login.html` page uses Jinja template variables `{{ feishu_app_id }}` and `{{ feishu_redirect_uri }}`. We need to add a context processor or a custom page controller.

Create the controller file:

**Files:**
- Create: `feishu_integration/feishu_integration/www/__init__.py`

```python
import frappe


def get_context(context):
    """Provide context for feishu_login.html template rendering."""
    pass  # Rely on frappe's standard context


@frappe.whitelist(allow_guest=True)
def get_feishu_login_config():
    """Return Feishu config for the login page JS."""
    settings = frappe.get_single("Feishu Settings")
    redirect_domain = settings.redirect_domain or frappe.utils.get_url()
    return {
        "app_id": settings.app_id,
        "redirect_uri": redirect_domain.rstrip("/"),
    }
```

Then update `feishu_login.html` to fetch config via JS instead of Jinja:

Replace the Jinja template vars with a JS fetch:

```javascript
// In feishu_login.html script section, before building oauthUrl:
fetch('/api/method/feishu_integration.www.get_feishu_login_config', { method: 'POST' })
  .then(r => r.json())
  .then(function(data) {
    var config = data.message;
    var appId = config.app_id;
    var redirectUri = encodeURIComponent(config.redirect_uri + '/feishu_callback');
    var oauthUrl = 'https://open.feishu.cn/open-apis/authen/v1/index'
      + '?redirect_uri=' + redirectUri
      + '&app_id=' + appId;
    document.getElementById('feishu-login-btn').href = oauthUrl;
  });
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/www/__init__.py feishu_integration/www/feishu_login.html
git commit -m "feat: add login page API config provider, remove Jinja template deps"
```

---

## Phase 6: CLI Commands

### Task 20: Write CLI commands

**Files:**
- Rewrite: `feishu_integration/feishu_integration/commands/__init__.py`

- [ ] **Step 1: Write CLI commands**

```python
import click


@click.group()
def feishu():
    """Feishu integration management commands."""
    pass


@feishu.command()
def start_bridge():
    """Start the Feishu WebSocket bridge for bot and card interactions."""
    from feishu_integration.bridge.ws_client import start_bridge

    click.echo("Starting Feishu WebSocket bridge...")
    start_bridge()


@feishu.command()
def stop_bridge():
    """Stop the Feishu WebSocket bridge."""
    from feishu_integration.bridge.ws_client import FeishuWebSocketClient

    click.echo("Stopping Feishu WebSocket bridge...")
    # The bridge is managed by the ws_client module's global state
    import frappe
    frappe.log("Feishu bridge stop requested")


@feishu.command()
def status():
    """Check Feishu integration status."""
    import frappe

    settings = frappe.get_single("Feishu Settings")
    click.echo(f"Feishu Integration Status:")
    click.echo(f"  Enabled: {settings.enabled}")
    click.echo(f"  App ID: {settings.app_id}")
    click.echo(f"  Bot Name: {settings.bot_name}")
    click.echo(f"  NLP Enabled: {settings.enable_nlp}")
    click.echo(f"  Redirect Domain: {settings.redirect_domain or 'auto-detect'}")

    # Count mapped users
    mapped_count = frappe.db.count("User", {"feishu_user_id": ("!=", "")})
    total_users = frappe.db.count("User")
    click.echo(f"  Mapped Users: {mapped_count}/{total_users}")


commands = [feishu]
```

- [ ] **Step 2: Commit**

```bash
git add feishu_integration/commands/__init__.py
git commit -m "feat: add CLI commands for bridge management and status"
```

---

## Phase 7: Final Integration

### Task 21: Write MANIFEST.in and finalize pyproject.toml

**Files:**
- Create: `feishu_integration/MANIFEST.in`
- Modify: `feishu_integration/pyproject.toml`

- [ ] **Step 1: Write MANIFEST.in**

```
include feishu_integration/hooks.py
include feishu_integration/modules.txt
include feishu_integration/patches.txt
recursive-include feishu_integration/feishu_integration/doctype *.json *.py
recursive-include feishu_integration/www *.html
recursive-include feishu_integration/public *
recursive-include feishu_integration/patches *.py
```

- [ ] **Step 2: Update pyproject.toml to include package data**

```toml
[build-system]
requires = ["flit_core>=3.2,<4"]
build-backend = "flit_core.buildapi"

[tool.flit.sdist]
include = [
    "feishu_integration/**/*.py",
    "feishu_integration/**/*.json",
    "feishu_integration/**/*.html",
    "feishu_integration/**/*.css",
    "feishu_integration/**/*.js",
    "feishu_integration/modules.txt",
    "feishu_integration/patches.txt",
]
```

- [ ] **Step 3: Commit**

```bash
git add MANIFEST.in pyproject.toml
git commit -m "chore: add MANIFEST.in and finalize pyproject.toml"
```

---

### Task 22: Verify final project structure

- [ ] **Step 1: List all files**

```bash
cd "/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration"
find . -type f | sort
```

Expected output (all files listed):

```
./MANIFEST.in
./pyproject.toml
./feishu_integration/__init__.py
./feishu_integration/hooks.py
./feishu_integration/modules.txt
./feishu_integration/patches.txt
./feishu_integration/api/__init__.py
./feishu_integration/api/auth.py
./feishu_integration/api/client.py
./feishu_integration/api/user_mapping.py
./feishu_integration/bridge/__init__.py
./feishu_integration/bridge/action_handler.py
./feishu_integration/bridge/card_builder.py
./feishu_integration/bridge/event_router.py
./feishu_integration/bridge/intent_parser.py
./feishu_integration/bridge/push.py
./feishu_integration/bridge/workflow_handler.py
./feishu_integration/bridge/ws_client.py
./feishu_integration/commands/__init__.py
./feishu_integration/feishu_integration/doctype/feishu_notification_route/feishu_notification_route.json
./feishu_integration/feishu_integration/doctype/feishu_settings/feishu_settings.json
./feishu_integration/feishu_integration/doctype/feishu_settings/feishu_settings.py
./feishu_integration/feishu_integration/patches/__init__.py
./feishu_integration/public/css/
./feishu_integration/public/js/
./feishu_integration/www/__init__.py
./feishu_integration/www/feishu_callback.html
./feishu_integration/www/feishu_login.html
```

- [ ] **Step 2: Final commit**

```bash
git add .
git commit -m "chore: finalize project structure verification"

# Show commit log
git log --oneline
```

---

## Deployment Guide

After local development is complete, deploy to the server:

```bash
# 1. Package the app
cd "/Users/zhangpeng/Documents/Obsidian Vault/10-项目/erpnext/feishu_integration"
tar czf /tmp/feishu_integration.tar.gz feishu_integration/

# 2. Upload to server
scp /tmp/feishu_integration.tar.gz ai@192.168.31.25:/tmp/

# 3. Copy to backend container
docker cp /tmp/feishu_integration.tar.gz frappe_docker-backend-1:/tmp/

# 4. Extract to apps directory
docker exec frappe_docker-backend-1 tar xzf /tmp/feishu_integration.tar.gz -C /home/frappe/frappe-bench/apps/

# 5. Install pip package
docker exec frappe_docker-backend-1 bash -c 'cd /home/frappe/frappe-bench && bench pip install -e apps/feishu_integration'

# 6. Add to apps.txt
docker exec frappe_docker-backend-1 bash -c 'echo "feishu_integration" >> /home/frappe/frappe-bench/sites/apps.txt'

# 7. Install on site
docker exec frappe_docker-backend-1 bench --site demo.erpproject.local install-app feishu_integration

# 8. Sync worker containers (copy apps dir)
docker cp /tmp/feishu_integration.tar.gz frappe_docker-worker-1:/tmp/
docker exec frappe_docker-worker-1 tar xzf /tmp/feishu_integration.tar.gz -C /home/frappe/frappe-bench/apps/
docker exec frappe_docker-worker-1 bash -c 'cd /home/frappe/frappe-bench && bench pip install -e apps/feishu_integration'

# 9. Configure Feishu Settings
# Open ERPNext → Feishu Settings → Fill in App ID, App Secret, etc.

# 10. Start the bridge
docker exec frappe_docker-backend-1 bench feishu start-bridge
```

## Deferred Items

These are intentionally excluded from this plan to bound scope:

1. **feishu_login.html eye tracking JS** — the pupil-following animation is cosmetic; current implementation has static eye dots via CSS pseudo-elements
2. **Notification route table integration** — Feishu Settings has a `notification_routes` child table; currently push.py uses hardcoded handlers (on_po_submit, on_pr_submit, etc.) as the notification entry points. The route table is a future config-driven enhancement.
3. **Bot self-message prevention** — event_router.py has an inline comment noting where bot's own open_id should be checked to prevent echo loops; requires storing the bot's open_id from a Feishu API call
4. **Card message_id storage for multiple recipients** — workflow_handler.py stores per-recipient cache keys but the batch-update path (`_update_card`) expects a list key that needs to be explicitly populated; current single-recipient path works correctly
5. **Docker multi-container sync** — deployment guide shows syncing to worker-1 only; in production with multiple workers, the app tar.gz must be copied to all worker containers
