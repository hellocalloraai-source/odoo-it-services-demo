# Known limitations

## Not included yet

| Feature (ERPNext) | Why | Suggested path |
| --- | --- | --- |
| GST e-invoicing (IRN/QR) and e-way bills | Odoo Community's connector goes through Odoo's paid IAP service; a direct connector needs a GSP account and its API credentials | Build a GSP connector module once the client chooses a GSP (see CREDENTIALS.md) |
| GSTR-1 / GSTR-3B return files | Community has GST tax reports via OCA `account_financial_report` (tax report by tax), but not the government JSON exports | Export module for GSTR-1 JSON, or file through the GSP |
| Payroll | Payroll is ERPNext HRMS (a separate app) and Odoo Enterprise only | OCA `payroll` (19.0 port pending), or an Indian payroll service |
| Finance books (parallel depreciation books) | No Community equivalent | Use separate asset profiles in `account_asset_management` for tax vs book depreciation |
| Asset shift allocation | No Community equivalent | Custom module if multi-shift depreciation is needed |
| Inventory dimensions | No Community equivalent | Use analytic accounts or lots where needed |
| Delivery trips (route planning) | No Community equivalent | Custom module or a routing service |
| Subcontracting inward (acting as a job worker) | Odoo Community covers outward subcontracting only | Custom module if the client does job work for others |
| Sales forecast | Not in Community | Use MIS Builder or spreadsheet exports |
| Appointments | Enterprise only in Odoo | OCA `calendar_*` modules or an external booking tool |
| MT940 / PDF bank statement import, Plaid bank sync | Not available for 19.0 / not relevant for Indian banks | CSV/XLSX, CAMT and OFX import are included |
| Telephony, EDI, YouTube interactions | Out of scope for the first release | |
| Tier validation on other documents | OCA `base_tier_validation` is not yet released for 19.0 | CalERP approval rules cover sales orders, purchase orders, invoices and bills |
| ISO management system (`mgmt_system`) | Not released for 19.0 | `calerp_quality_management` covers the ERPNext quality module |

## Behaviour differences

See "Documented deviations" in [FEATURE_MAP.md](FEATURE_MAP.md): invoice discounting accounting, scorecard variables, approvals on confirm/post, party items without brands.

## Operational notes

- **Odoo Online** (`*.odoo.com`) cannot run CalERP, because it does not allow custom or OCA modules. CalERP needs a self-hosted server (Docker or source install) or Odoo.sh.
- The installer only switches to the Indian chart of accounts on a company with **no journal entries**. Additional companies created later should be created with country India so Odoo loads the Indian chart for them.
- OCA modules are pinned to tested commits. Moving the pins (`fetch_oca.sh --update`) needs a full test run first.
- The interface ships in English (en_IN number and date formats). Other Indian languages can be activated in *Settings* > *Languages*; CalERP's own screens are not translated yet.
- Branding: user-visible Odoo branding is replaced in the web client, login page, emails and reports. Technical pages (for example `/web/database` when enabled, or server error pages shown before the web client loads) may still show Odoo's name.
