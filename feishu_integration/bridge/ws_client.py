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
        self._reconnect_delay = 1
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
        self._reconnect_delay = 1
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
