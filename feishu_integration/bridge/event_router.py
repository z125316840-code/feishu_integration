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
