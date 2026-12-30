# Pre-Launch QA Report (Synthetic Sample)

- **Target:** Fictional SaaS Checkout API (`demo_app/server.py`, local synthetic build)
- **Tester:** Ye Hong (`China, UTC+8`)
- **Date:** 2026-12-30
- **Environment:** macOS Tahoe 26.5.2 (arm64), Python 3.x, `pytest 9.2.0`
- **Notice:** Self-built synthetic demo with **zero client data**.

## Release Recommendation

- **Buggy Build (`bug_mode=True`):** **NO-GO** — 2 critical revenue/billing defects (`BUG-01`, `BUG-02`) + 1 missing security header baseline (`BUG-03`).
- **Fixed Build (`bug_mode=False`):** **GO** — `7/7` baseline checks passing (`TC-01`–`TC-07`), plus `1` fault-injection negative control (`TC-08`) verifying defect detection.

## Test Case Execution Matrix

| ID | Flow / Assertion | Expected | Result (Buggy) | Result (Fixed) |
| :--- | :--- | :--- | :--- | :--- |
| `TC-01` | Health + security headers | `200`, CSP / XFO / nosniff set | **FAIL** (`BUG-03`) | PASS |
| `TC-02` | Coupon `LAUNCH20` drawer vs checkout | Both equal `$20.00` | **FAIL** (`BUG-01`) | PASS |
| `TC-03` | Invalid qty (`0`, `-3`, `101`, `"two"`) | `400 invalid_qty` | PASS | PASS |
| `TC-04` | Malformed JSON body | `400 invalid_json`, no stack trace | PASS | PASS |
| `TC-05` | Duplicate `POST /api/orders` retry | Single order, `deduplicated=true` | **FAIL** (`BUG-02`) | PASS |
| `TC-06` | Missing idempotency key | `400 missing_idempotency_key` | PASS | PASS |
| `TC-07` | Unknown route | `404 not_found` | PASS | PASS |
| `TC-08` | Negative control (fault injection) | Suite detects all 3 defects | Verified | PASS |

## Prioritized Defect Log

### `BUG-01` [Critical] Checkout ignores coupon discount shown in cart drawer
- **Repro:** `POST /api/checkout/quote` with `{"qty": 2, "unit_price": 12.5, "coupon": "LAUNCH20"}`
- **Expected:** `drawer_total == 20.0` and `checkout_total == 20.0`
- **Actual (`bug_mode=True`):** `drawer_total == 20.0`, `checkout_total == 25.0` (the checkout quote was `$5.00` higher than the drawer total; no real payment is processed in this synthetic demo)
- **Fix:** Compute checkout total from the same server-side pricing function used for the drawer quote.

### `BUG-02` [Critical] Duplicate retry creates two orders for one idempotency key
- **Repro:** Send `POST /api/orders` twice with `{"idempotency_key": "req-dup-001", "amount": 20.0}`
- **Expected:** 1 stored order; 2nd call returns `200` with `deduplicated: true` and same `order_id`
- **Actual (`bug_mode=True`):** 2 stored orders (`ord_1`, `ord_2`), double-charge risk on flaky mobile networks
- **Fix:** Enforce unique lock/lookup on `idempotency_key` before persisting a new order.

### `BUG-03` [Medium] Missing baseline browser security headers
- **Repro:** `GET /health`
- **Expected:** `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`
- **Actual (`bug_mode=True`):** All three headers omitted
- **Fix:** Apply centralized response header middleware across API/app routes.
