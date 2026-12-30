# SaaS Pre-Launch QA Pack (Synthetic Sample)

> **Disclosure:** Self-built synthetic demo created by **Ye Hong** (`China, UTC+8`) using fictional data. Contains **zero client data**, **zero private credentials**, and **zero external scraping**.

This repo shows the exact **executable deliverable** buyers receive instead of a static spreadsheet:

1. **Test Plan + Prioritized Defect Report** ([PRELAUNCH_QA_REPORT_SAMPLE.md](./PRELAUNCH_QA_REPORT_SAMPLE.md)) — environment matrix, test-case execution table (`PASS`/`FAIL`), severity-ranked bugs with reproducible steps, and a clear `GO / NO-GO` release note.
2. **Runnable Regression Suite** ([tests/test_api_and_flows.py](./tests/test_api_and_flows.py)) — `pytest` tests verifying critical API/checkout invariants (duplicate-submit idempotency, discount math consistency, input validation, error-leak protection, security headers).
3. **CI Workflow** ([.github/workflows/qa-smoke.yml](./.github/workflows/qa-smoke.yml)) — runs the suite automatically on every push / PR via GitHub Actions.

## Typical Fixed-Price Packages

| Package | Scope | Delivery |
| :--- | :--- | :--- |
| **Pre-Launch QA Pass (`$45–$80`)** | 15–20 critical flows on macOS Chrome + iPhone Safari, prioritized bug report with screenshots/repro steps, 1 free re-verify after fixes | 48h |
| **Automated Regression Pack (`$80–$250`)** | Runnable `pytest` / Playwright smoke & API regression suite wired into GitHub Actions + concise README | 3–5 days |

## Run Locally

```bash
python3 -m pytest -v
```

The test fixture spins up the local synthetic target app (`demo_app/server.py`) on an ephemeral localhost port in both **clean baseline** (`bug_mode=False`) and **injected-defect** (`bug_mode=True`) modes — proving every assertion genuinely catches real regressions.

## Contact

- Email: `h2697930443@gmail.com`
- Portfolio: `https://h2697930443-hub.github.io`
- GitHub: `https://github.com/h2697930443-hub`
