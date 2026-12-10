# CalERP testing report

Date: 10 December 2026. Environment: Odoo 19.0 Community (commit `ccb64241`), Python 3.13, PostgreSQL 16, OCA 19.0 modules at the commits in `deploy/oca-repos.txt`.

## 1. Fresh install of the complete platform

`odoo-bin -d calerp_full -i calerp --test-enable` on an empty database.

| Check | Result |
| --- | --- |
| Modules installed | **205** (Odoo standard, OCA and CalERP), in 2 min 13 s |
| Errors or critical log lines | **None** |
| Warnings | One, expected: logged by the installer test that checks a company with existing entries is left alone |
| Main company after install | Country India, currency INR, Indian chart of accounts with GST taxes, Asia/Kolkata |
| Automated tests | **62 of 62 passed, 0 failed, 0 errors** |

## 2. Automated tests by module

All tests are Odoo `TransactionCase` tests run post-install against the full platform. They exercise the business rules through the ORM, the same paths the user interface uses.

| Module | Tests | What they cover |
| --- | --- | --- |
| `calerp` | 3 | Indian chart, INR and GST taxes loaded; new users start on the dashboard; a company with journal entries is never switched to another chart |
| `calerp_base` | 4 | Auditor can read sales orders but cannot edit them or create journal entries; company brand defaults |
| `calerp_dashboard` | 4 | Admin sees every section; quotations are counted; this month's revenue includes a posted invoice; sections follow the user's access rights |
| `calerp_approvals` | 11 | Below-limit orders confirm; above-limit orders block, then request and approve; approval lapses when the amount changes; approvers confirm directly; average, price-cut and category discount rules; a user rule overrides a global one; purchase order and invoice limits; rule validation |
| `calerp_supplier_scorecard` | 8 | Default criteria; on-time supplier scores 100; late supplier falls to a *prevent* standing and is blocked on RFQ and PO; weights must total 100; standings must be continuous; formula validation; no activity scores 100; partner search by scorecard |
| `calerp_contracts` | 8 | Template rendering; status rules; fulfilment rules; signature fields required; signed submitted contract locked; date validation; party must match the linked document; access by party type |
| `calerp_quality_management` | 8 | Reviews copy objectives and compute status; foreign objectives refused; review schedule per frequency; cron creates one review per day; actions complete with resolutions; procedure tree; feedback average; non-conformance notifies its owner |
| `calerp_treasury` | 5 | Full discounting cycle posts balanced entries; an invoice cannot be discounted twice or for more than is outstanding; *Add Open Invoices*; bank guarantee lifecycle |
| `calerp_equity_register` | 5 | Share range arithmetic; issue, transfer and buy-back with holdings and entries; cannot issue twice or sell unheld shares; cancel restores the register and is blocked by dependent transfers; validations |
| `calerp_party_items` | 6 | Product pickers filtered by customer/supplier rules (including contacts of a company and category children); unrestricted parties; saving disallowed lines refused; changing the order's customer re-checks lines; sales order form works with the extended domain |
| `calerp_theme` | 0 | Covered by the browser checks below |

## 3. Docker deployment

| Step | Result |
| --- | --- |
| `docker build -f deploy/Dockerfile` (on `odoo:19.0`) | Built successfully: OCA repositories fetched at pinned commits, Python requirements installed |
| `docker compose up -d db` then `run --rm calerp init` | Database `calerp` created and all modules installed in 2 min 36 s, Indian chart loaded |
| `docker compose up -d` | Server up with 2 workers; `GET /web/login` returns 200 with title *CalERP* |
| Entrypoint guards | Refuses to start without `DB_PASSWORD` or with the default `ADMIN_PASSWD` |

Note: the build was run in a sandbox whose HTTPS proxy needs an extra CA certificate, so the test build added that certificate in a local copy of the Dockerfile. The committed Dockerfile is otherwise identical and needs no change on a normal server.

## 4. Browser checks (Playwright, Chromium, 1440×900)

Against the Docker deployment, signed in as admin:

| Screen | Result |
| --- | --- |
| Login page | CalERP split-screen sign-in ([screenshot](screenshots/login.png)) |
| Dashboard (home after sign-in) | Renders all sections in ₹; empty states on a new database ([screenshot](screenshots/dashboard.png)) |
| New customer invoice | INR, Indian fiscal year numbering `INV/26-27/0001` ([screenshot](screenshots/invoice-india.png)) |
| Customer-specific items, approval rules | Lists and empty-state help render ([screenshot](screenshots/party-items.png)) |
| Browser tab titles | "Dashboard · CalERP", "Draft Invoice · CalERP", and so on |
| JavaScript console errors | **None** on all screens visited |

Earlier development runs also checked the sales order form styling, kanban views, the CalERP PDF report layout and email footers.

## 5. Not yet tested

- Load and performance testing with many concurrent users.
- A user acceptance test with the client's real processes and data (recommended before go-live: run each process in the USER_GUIDE end to end with the client's own users).
- Upgrading from a future CalERP version (no previous version exists yet).
- Printing on the client's printers and email delivery through the client's mail server.
