# Odoo demo seed pack (ALL DATA SIMULATED)
Company label: "Demo - IT Services Pilot". Not real Cognizant data.

## Files (import in this order via Odoo UI: list view > Favorites/⚙ > Import records)
1. 01_clients.csv      -> Contacts (res.partner). Map country_id by name.
2. 02_employees.csv    -> Employees (hr.employee). Create departments first if import won't auto-create. hourly_cost_usd -> Hourly Cost.
3. 03_projects.csv     -> Projects (project.project). Set billing: T&M = timesheets on SO; Fixed = milestones; Managed = recurring.
4. 04_timesheets.csv   -> Timesheets (account.analytic.line), 12.6k rows, 5 daily lines/week/employee, Jul 6 - Dec 4 2026.
5. 05_invoice_plan.csv -> NOT an import. Blueprint of 64 invoices, already reconciled to timesheets/contract values.
   target_state: paid / open_not_due / overdue / disputed. Use it to create/post invoices and register payments.

## Story baked into data
- Star account: Northbridge Bank (3 projects).
- Troubled: "Hospital ERP Migration" - fixed price $300k, delivery cost ~ $344k (negative margin).
- 4 overdue + 2 disputed invoices. 22 not yet due.
- FX assumption (per 1 USD): GBP 0.79, EUR 0.92, INR 84. Bill/cost rates by grade in 02 (cost) and generator.

## Rules for Claude (save tokens)
- Do NOT re-generate data. Never print rows; counts + max 3 samples.
- Prefer UI/CSV import for bulk (employees, timesheets). Use API only for config, invoices, automations, dashboards, Knowledge article.
- Verify with counts: 12 partners, 180 employees, 16 projects, 12,601 timesheet lines, ~91,033 hours.
