# Odoo demo ERP – "Demo – IT Services Pilot"

All data in this repository is **simulated**. It is not real client or employee data.

This repository holds the seed pack, build scripts and demo materials for an IT services pilot built on an Odoo 19 Enterprise trial with India localization.

> **CalERP by Callora** (a complete, self-hosted ERP on Odoo 19 Community for Indian businesses) lives in [`calerp/`](calerp/README.md). Start with its README.

## Contents

| Path | What it is |
| --- | --- |
| `seed_pack/` | Seed data: 12 clients, 180 employees, 16 projects, 12,601 timesheet rows, 64-invoice plan, Knowledge article source |
| `scripts/build.py` | Builds per-invoice lines from `05_invoice_plan.csv` and checks totals against the plan |
| `scripts/pay.py` | Builds invoice and line payloads for loading through the Odoo connector |
| `docs/demo_pack.md` | 15-minute demo script, top 10 objections, ROI summary, limitations and build log |

## Built in Odoo

- 3 must-work flows: Lead → SO → Project → Timesheets → Invoice → Payment; fixed-price milestone → invoice; CFO view (margin, utilization, aging)
- 64 invoices posted (totals match the plan per currency): 36 paid, 4 overdue, 2 disputed
- Automation rule: adding the Margin Risk tag to a project creates a margin-review To-Do
- Knowledge article "Implementation Notes - IT Services Pilot" with build log

See `docs/demo_pack.md` for the honest limitations list.
