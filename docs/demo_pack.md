# IT Services Pilot – Odoo Demo Pack

Dec 10, 2026

## 15-minute demo script

All three must-work flows run live on callora1.odoo.com against simulated data for "Demo – IT Services Pilot" (12 clients, 180 staff, 16 projects, 64 invoices). Say up front: all data is simulated.

| Min | Segment | Click path | Say |
| --- | --- | --- | --- |
| 0–1 | Context | Home menu | One database: CRM, Sales, Project, Timesheets, Accounting, Employees, Knowledge. INR books with USD/GBP/EUR clients. |
| 1–4 | Flow 1a: Lead to SO | CRM → Pipeline → "Northbridge Bank - AIOps Command Centre (DEMO LIVE FLOW)" → New Quotation → add T&M grade products (e.g. Senior Associate, Lead) → Send → Confirm | Pipeline to SOW in one record. Confirming creates the project automatically. |
| 4–7 | Flow 1b: Project, timesheets, invoice, payment | Project → Core Banking Modernization → Timesheets tab (employee-rate map per grade) → Sales → Orders → its SO → Create Invoice (Regular) → Confirm → Pay → Bank | Hours drive billing. Rates per employee grade, not a spreadsheet. Payment lands in the bank journal. |
| 7–10 | Flow 2: Fixed-price milestone | Project → Fraud Analytics Platform → Milestones → M4 (due 18 Dec 2026) → tick Reached → Sales order → Create Invoice → Confirm | 20/30/30/20 milestone billing. Only reached milestones become invoiceable, which is the approval gate. |
| 10–14 | Flow 3: CFO view | Project → Hospital ERP Migration → Updates (Off Track) and Profitability panel → Timesheets → Reporting → Timesheets (group by Employee/Project for utilization) → Accounting → Reporting → Aged Receivable | Margin per project, utilization, and aging in live data. 4 overdue and 2 disputed invoices show up. |
| 14–15 | Controls and close | Settings → Technical → Automation Rules (debug mode) → "Low-margin alert"; Knowledge → Implementation Notes | Add the Margin Risk tag to a project and a margin-review To-Do is created. The build log is in Knowledge. |

Live automation demo: open Project → Smart Factory Analytics → add tag Margin Risk → Save. A To-Do "Margin review: confirm EAC, change request or rate revision" appears for the PM.

Before the demo: log in, enable debug mode once (`?debug=1`), and keep Fraud M4 and the Northbridge lead untouched.

## Top 10 objections

| # | Objection | Answer |
| --- | --- | --- |
| 1 | "Odoo is an SMB tool; we run SAP/Oracle." | Pilot one BU of \~180 staff, not a group-wide replacement. Odoo runs multi-company, multi-currency and GST in one database, as shown with USD/GBP/EUR/INR invoices. |
| 2 | "Can it handle T&M at grade-based rates?" | Yes. 71 employee-to-rate mappings bill 91,033 timesheet hours to the correct SO line per grade. |
| 3 | "Fixed-price milestones need approval." | Milestones become invoiceable only when marked Reached. Flow 2 demonstrates the gate. |
| 4 | "Where is project margin?" | The Project Profitability panel shows revenue against timesheet cost per project. A Margin Risk tag triggers a review task automatically. |
| 5 | "Utilization reporting?" | Timesheet analysis by employee, department and project, with billable vs non-billable. Spreadsheet dashboards can pivot it further. |
| 6 | "Receivables and collections?" | The Aged Receivable report shows 28 open invoices, 4 of them overdue. Follow-up reminders are built into Accounting. |
| 7 | "Access control and SoD?" | Native groups map to Delivery Head, PM, HR, Finance and Admin. Record rules restrict PMs to their own projects. |
| 8 | "Customization debt?" | Configuration first: automation rules, Studio fields and approval rules require no code and survive upgrades. |
| 9 | "Scale and performance?" | The pilot holds 12,601 seed timesheet rows (loaded as 743 monthly lines). Scaling path: a company per region, then waves by BU. |
| 10 | "Is this data real?" | No. All data is simulated for the demo, and the build log in Knowledge separates configured items from simulated ones. |

## One-page ROI summary

Illustrative only: about ₹17M a year of benefit plus ₹11M of one-time cash release for one 180-person BU, before licence and implementation cost. Every input below is an assumption to replace with the client's actuals.

The pilot BU bills about ₹403M in the simulated period (USD 2.71M, GBP 0.80M, EUR 0.37M, INR 57.0M, converted at 84 INR/USD). Annualised, that is roughly ₹800M.

| Lever | Assumption | Annual value (₹M) |
| --- | --- | --- |
| Faster billing and collections | DSO falls 5 days on ₹800M billing (one-time cash release, shown at 10% cost of capital as ₹11M) | 1.1 |
| Revenue leakage closed | Unbilled T&M hours fall by 1% of billing, as timesheets drive invoices | 8.0 |
| Finance effort | 3 billing/AR FTEs save 30% of time at ₹1.5M loaded cost each | 1.4 |
| PMO reporting | Margin and utilization reports no longer built in spreadsheets: 16 PMs save 2 h/week | 2.4 |
| Fewer disputes and write-offs | Disputed billing falls by 0.5% of billing through milestone gates | 4.0 |
| Licence consolidation | Retired point tools for timesheets, PSA and CRM | Client to quantify |
| **Total (excluding one-time cash)** |  | **16.9 a year (plus 11 one-time cash)** |

Costs to put against it: Odoo Enterprise per-user licences (get a current quote), an implementation partner for a phased roll-out, and data migration. Next step: run the same model with the client's real DSO, leakage and headcount figures.

## Honest limitations

- **Simulated data only.** Every client, person, hour, amount, tax ID and payment is simulated.
- **Timesheets aggregated.** The 12,601 seed rows were loaded as 743 monthly lines per employee and project. Total hours match (91,033.2 h).
- **Timesheets not validated.** The validation flag cannot be set through the API. Billing still works from delivered quantities.
- **Invoice numbers.** Odoo numbers the 64 invoices INV/26-27/0001–0064 by date, so the plan numbers live in the Reference field.
- **Payments show "In Payment".** 36 invoices are paid, but no bank statements are imported to reconcile them.
- **Disputes** are flagged in the invoice reference. There is no follow-up block flag in this version.
- **Export revenue** posts to the default Local Sales income account. No separate export account is mapped.
- **Milestone reached dates** show the load date, not historical dates.
- **Apps not installed:** Studio, Subscriptions, Time Off, Recruitment, Expenses, Appraisal and Purchase. Retainers run as manual SO lines instead of Subscriptions.
- **Access roles** use Odoo's standard groups. No custom Delivery Head, PM, HR, Finance or Admin role records were created.
- **Automation rules** cannot be written through the API connector. The one rule was built in the UI and tested: it created a To-Do on Clinical Trials.
- **Revenue recognition** for fixed-price work (percentage of completion) needs further configuration.

## Build log

| Area | Configured (real) | Simulated |
| --- | --- | --- |
| Company | "Demo – IT Services Pilot", INR, GST, 4 currencies, 60-day terms | GSTIN, address |
| Master data | 12 clients, 180 employees, 10 departments, 6 grades, 10 service products | All names and IDs |
| Delivery | 16 SOs and projects, 24 milestones, 71 grade-rate mappings, 743 timesheet lines | Hours |
| Finance | 64 invoices posted (totals match plan per currency), 36 payments | Dates, 4 overdue, 2 disputed |
| CRM | 5 open opportunities, including the live-flow Northbridge lead | Deal values |
| Controls | Automation "Low-margin alert" (Margin Risk tag creates a PM To-Do); Off Track project update | — |
| Knowledge | Article "Implementation Notes - IT Services Pilot" with build log | — |
