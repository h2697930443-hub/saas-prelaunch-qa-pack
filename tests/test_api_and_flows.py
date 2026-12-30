"""Runnable API & checkout regression suite for the synthetic SaaS target."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from typing import Any

import pytest

from demo_app.server import create_app_server


def _start_server(bug_mode: bool):
    server, state = create_app_server(port=0, bug_mode=bug_mode)
    host, port = server.server_address
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, f"http://{host}:{port}", state


def _req(base: str, method: str, path: str, payload: dict[str, Any] | None = None, raw: bytes | None = None):
    data = raw if raw is not None else (json.dumps(payload).encode("utf-8") if payload is not None else None)
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8")), dict(e.headers)


@pytest.fixture()
def fixed_app():
    server, base, state = _start_server(bug_mode=False)
    try:
        yield base, state
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture()
def buggy_app():
    server, base, state = _start_server(bug_mode=True)
    try:
        yield base, state
    finally:
        server.shutdown()
        server.server_close()


def test_tc01_health_and_security_headers(fixed_app):
    base, _ = fixed_app
    status, body, headers = _req(base, "GET", "/health")
    assert status == 200
    assert body["status"] == "ok"
    assert "Content-Security-Policy" in headers
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-Content-Type-Options") == "nosniff"


def test_tc02_discount_consistency_drawer_vs_checkout(fixed_app):
    base, _ = fixed_app
    status, body, _ = _req(base, "POST", "/api/checkout/quote", {"qty": 2, "unit_price": 12.5, "coupon": "LAUNCH20"})
    assert status == 200
    assert body["subtotal"] == 25.0
    assert body["discount"] == 5.0
    assert body["drawer_total"] == 20.0
    assert body["checkout_total"] == body["drawer_total"]


def test_tc03_invalid_quantity_rejected_cleanly(fixed_app):
    base, _ = fixed_app
    for bad_qty in (0, -3, 101, "two"):
        status, body, _ = _req(base, "POST", "/api/checkout/quote", {"qty": bad_qty, "unit_price": 10})
        assert status == 400
        assert body["error"] == "invalid_qty"


def test_tc04_malformed_json_no_stack_trace_leak(fixed_app):
    base, _ = fixed_app
    status, body, _ = _req(base, "POST", "/api/checkout/quote", raw=b"{bad json")
    assert status == 400
    assert body == {"error": "invalid_json"}


def test_tc05_idempotent_order_submit_prevents_double_charge(fixed_app):
    base, state = fixed_app
    payload = {"idempotency_key": "req-abc-001", "amount": 20.0}
    s1, b1, _ = _req(base, "POST", "/api/orders", payload)
    s2, b2, _ = _req(base, "POST", "/api/orders", payload)
    assert s1 == 201 and b1["deduplicated"] is False
    assert s2 == 200 and b2["deduplicated"] is True
    assert b1["order_id"] == b2["order_id"]
    assert len(state["orders"]) == 1


def test_tc06_missing_idempotency_key_rejected(fixed_app):
    base, _ = fixed_app
    status, body, _ = _req(base, "POST", "/api/orders", {"amount": 20.0})
    assert status == 400
    assert body["error"] == "missing_idempotency_key"


def test_tc07_unknown_route_returns_404(fixed_app):
    base, _ = fixed_app
    status, body, _ = _req(base, "GET", "/api/does-not-exist")
    assert status == 404
    assert body["error"] == "not_found"


def test_tc08_suite_catches_all_three_injected_regressions(buggy_app):
    base, state = buggy_app
    _, _, headers = _req(base, "GET", "/health")
    assert "Content-Security-Policy" not in headers
    assert "X-Frame-Options" not in headers
    assert "X-Content-Type-Options" not in headers

    _, quote, _ = _req(base, "POST", "/api/checkout/quote", {"qty": 2, "unit_price": 12.5, "coupon": "LAUNCH20"})
    assert quote["checkout_total"] != quote["drawer_total"]

    payload = {"idempotency_key": "req-dup-001", "amount": 20.0}
    _req(base, "POST", "/api/orders", payload)
    _req(base, "POST", "/api/orders", payload)
    assert len(state["orders"]) == 2
