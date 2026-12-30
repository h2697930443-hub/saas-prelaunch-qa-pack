"""Minimal synthetic SaaS checkout/signup HTTP server for QA regression demos.

Supports two modes via bug_mode flag:
  - False (default): fixed baseline behavior (all QA checks PASS).
  - True: injects 3 realistic pre-launch regressions (cart vs checkout discount
    mismatch, duplicate-submit double-charge, missing CSP header).
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


def create_app_server(port: int = 0, bug_mode: bool = False) -> tuple[ThreadingHTTPServer, dict[str, Any]]:
    state: dict[str, Any] = {
        "bug_mode": bug_mode,
        "orders": {},
        "lock": threading.Lock(),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            if not state["bug_mode"]:
                self.send_header("Content-Security-Policy", "default-src 'self'")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send_json(200, {"status": "ok", "mode": "buggy" if state["bug_mode"] else "fixed"})
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"error": "invalid_json"})
                return

            if self.path == "/api/checkout/quote":
                qty = data.get("qty")
                unit_price = data.get("unit_price")
                coupon = data.get("coupon", "")
                if not isinstance(qty, int) or qty <= 0 or qty > 100:
                    self._send_json(400, {"error": "invalid_qty"})
                    return
                if not isinstance(unit_price, (int, float)) or unit_price <= 0:
                    self._send_json(400, {"error": "invalid_price"})
                    return
                subtotal = round(qty * float(unit_price), 2)
                discount = round(subtotal * 0.2, 2) if coupon == "LAUNCH20" else 0.0
                drawer_total = round(subtotal - discount, 2)
                checkout_total = subtotal if state["bug_mode"] else drawer_total
                self._send_json(
                    200,
                    {
                        "subtotal": subtotal,
                        "discount": discount,
                        "drawer_total": drawer_total,
                        "checkout_total": checkout_total,
                    },
                )
                return

            if self.path == "/api/orders":
                idem_key = str(data.get("idempotency_key", "")).strip()
                amount = data.get("amount")
                if not idem_key:
                    self._send_json(400, {"error": "missing_idempotency_key"})
                    return
                if not isinstance(amount, (int, float)) or amount <= 0:
                    self._send_json(400, {"error": "invalid_amount"})
                    return
                with state["lock"]:
                    if not state["bug_mode"] and idem_key in state["orders"]:
                        existing = state["orders"][idem_key]
                        self._send_json(200, {"order_id": existing["order_id"], "deduplicated": True, "amount": existing["amount"]})
                        return
                    order_id = f"ord_{len(state['orders']) + 1}"
                    state["orders"][idem_key if not state["bug_mode"] else f"{idem_key}_{order_id}"] = {
                        "order_id": order_id,
                        "amount": float(amount),
                    }
                self._send_json(201, {"order_id": order_id, "deduplicated": False, "amount": float(amount)})
                return

            self._send_json(404, {"error": "not_found"})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return server, state
