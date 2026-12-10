# CalERP by Callora

**Intelligent Business Management Platform.** CalERP is a complete ERP for Indian businesses, built natively on **Odoo 19 Community** (self-hosted). It recreates the functional scope of ERPNext using Odoo's standard apps, curated OCA community modules, and ten CalERP modules that fill the remaining gaps and give the whole product one premium, consistent look.

![CalERP dashboard](docs/screenshots/dashboard.png)

## What you get

| Area | Provided by |
| --- | --- |
| Accounting, GST (Indian chart of accounts, taxes, fiscal year April–March), invoicing, payments | Odoo `account` + `l10n_in` |
| Financial reports (trial balance, general ledger, aged partner balance, open items), MIS reports | OCA `account_financial_report`, `mis_builder` |
| Bank reconciliation, statement import (CSV/XLSX, CAMT, OFX) | OCA `account_reconcile_oca`, `account_statement_import_*` |
| Fixed assets, budgets, fiscal years, credit control (dunning), partner statements | OCA `account_asset_management`, `account_budget_oca`, `account_fiscal_year`, `account_credit_control`, `partner_statement` |
| CRM, sales, blanket orders, commissions, subscriptions | Odoo `crm`, `sale_management`; OCA `sale_blanket_order`, `sale_commission_oca`, `subscription_oca` |
| Purchasing, purchase requests | Odoo `purchase`; OCA `purchase_request` |
| Inventory, landed costs | Odoo `stock`, `stock_landed_costs` |
| Manufacturing, subcontracting, multi-level MRP | Odoo `mrp`, `mrp_subcontracting`; OCA `mrp_multi_level` |
| Quality inspections | OCA `quality_control_oca` |
| Projects, timesheets, helpdesk with SLAs | Odoo `project`, `hr_timesheet`, `sale_timesheet`; OCA `helpdesk_mgmt`, `helpdesk_mgmt_sla` |
| HR, fleet, maintenance plans, repairs, point of sale, loyalty | Odoo `hr`, `fleet`, `maintenance`, `repair`, `point_of_sale`, `loyalty`; OCA `maintenance_plan` |
| **CalERP modules** | see below |

### CalERP modules (`addons/`)

| Module | What it does |
| --- | --- |
| `calerp` | One-click installer. Installs everything above and sets the main company up for India (Indian chart of accounts and GST, INR, Asia/Kolkata). Never changes a chart of accounts that already has entries. |
| `calerp_base` | CalERP settings (product name, tagline, support email), CalERP menu, **Auditor** (read-only) and **CalERP Manager** roles. |
| `calerp_theme` | The CalERP look: Inter typeface, neutral palette, restyled lists, forms, kanban and buttons, split-screen login, branded browser title, emails and PDF report layout. Odoo branding is replaced throughout the main user-facing screens. |
| `calerp_dashboard` | Home dashboard with live KPIs for finance, sales, CRM, purchasing, inventory, manufacturing, projects and helpdesk. Every tile opens the matching filtered list, and each user sees only what their access rights allow. |
| `calerp_approvals` | Authorization rules: require approval of sales orders, purchase orders, invoices or bills above a grand total or discount threshold, per user, group or everyone. |
| `calerp_supplier_scorecard` | Supplier scorecards with weighted criteria and formulas, period scoring, standings, and automatic warnings or blocks on RFQs and purchase orders. |
| `calerp_contracts` | Contracts with templates, signature locking, fulfilment checklists and status tracking for customers, suppliers and employees. |
| `calerp_quality_management` | Quality management system: procedures, goals and reviews, non-conformances, actions, meetings, customer feedback. |
| `calerp_treasury` | Bank guarantees with expiry reminders; invoice discounting (loans against receivables) with accounting entries. |
| `calerp_equity_register` | Share register: share types, shareholders, issue/buy-back/transfer with journal entries and folio-wise holdings. |
| `calerp_party_items` | Restrict which products a customer can buy or a supplier can supply. |

## Documentation

| Document | Read it to |
| --- | --- |
| [docs/INSTALL.md](docs/INSTALL.md) | Install CalERP on a server (Docker) or for development |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Run it in production: HTTPS, backups, upgrades, sizing, security checklist |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Set up users and roles, and use the CalERP features |
| [docs/FEATURE_MAP.md](docs/FEATURE_MAP.md) | See how each ERPNext module maps to CalERP, with documented deviations |
| [docs/CREDENTIALS.md](docs/CREDENTIALS.md) | Know which external credentials each integration needs |
| [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md) | See what was tested and the results |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Know what is not included yet |

## Quick start (Docker)

```bash
cd calerp
cp deploy/.env.example deploy/.env        # set DB_PASSWORD and ADMIN_PASSWD
C="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"
$C build
$C up -d db
$C run --rm calerp init                    # creates the 'calerp' database (about 3 minutes)
$C up -d
```

Open http://localhost:8069, sign in as `admin` / `admin`, and change the password straight away.

## Licensing

CalERP modules are © Callora, licensed LGPL-3. Odoo Community is LGPL-3 and the OCA modules are AGPL-3 or LGPL-3. No ERPNext (GPL-3) source code is included: ERPNext was studied as a functional reference and every feature was reimplemented from scratch. The Inter typeface is bundled under the SIL Open Font License.
