# Implementation Notes - IT Services Pilot
**Scope:** one business unit, ~180 delivery staff, 12 clients, 16 projects, 3 delivery centers (Bhopal, Chennai, Pune).
**Modules and why:** CRM + Sales (pipeline to SOW), Project + Timesheets (delivery and billing basis), Accounting (multi-currency USD/GBP/EUR/INR), Employees + Time Off (HR core), Helpdesk (client SLA tracking), Knowledge (delivery playbooks).
**Billing models configured:** T&M (invoice from timesheets), Fixed price (milestone invoices 20/30/30/20), Managed services (monthly retainer).
**Controls:** timesheet approval, overdue invoice reminders, low-margin project alert, role-based access (Delivery Head, PM, HR, Finance, Admin).
**Dashboards:** revenue by vertical, project margin, utilization, receivables aging.
**Scaling path:** add companies per region, intercompany rules, localization (GST), then migrate remaining units in waves.
**Known limits:** simulated data; trial constraints; advanced revenue recognition needs further configuration.
