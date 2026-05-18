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
