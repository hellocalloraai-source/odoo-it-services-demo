# ERPNext to CalERP feature map

ERPNext (the `develop` branch supplied by Callora) was studied module by module as a **functional reference**. Its code is GPL-3 and was not copied: every CalERP feature is a fresh implementation on Odoo 19's ORM.

Legend: **Odoo** = Odoo 19 Community app, **OCA** = Odoo Community Association module (pinned in `deploy/oca-repos.txt`), **CalERP** = module in `addons/`, **Not included** = see [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## Accounts

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Chart of accounts, journals, journal entries, multi-currency | Yes | Odoo `account` |
| Sales/purchase invoices, payments, payment terms, credit/debit notes | Yes | Odoo `account` |
| GST (India): taxes, HSN, GSTIN, place of supply, fiscal year April–March | Yes | Odoo `l10n_in` (installed and configured by `calerp`) |
| Bank reconciliation tool, bank transactions | Yes | OCA `account_reconcile_oca` |
| Bank statement import (CSV/XLSX, CAMT.053, OFX) | Yes | OCA `account_statement_import_*` |
| General ledger, trial balance, aged receivables/payables, open items, journal ledger, VAT report | Yes | OCA `account_financial_report` |
| Custom financial statements | Yes | OCA `mis_builder` |
| Budgets | Yes | OCA `account_budget_oca` |
| Accounting periods / fiscal years | Yes | OCA `account_fiscal_year` |
| Dunning | Yes | OCA `account_credit_control` |
| Statement of accounts (customer/supplier) | Yes | OCA `partner_statement` |
| Authorization rules / control | Yes | **CalERP `calerp_approvals`** |
| Bank guarantees | Yes | **CalERP `calerp_treasury`** |
| Invoice discounting | Yes (deviation 1) | **CalERP `calerp_treasury`** |
| Share register, share transfer, shareholders | Yes | **CalERP `calerp_equity_register`** |
| Finance books (parallel depreciation books) | Not included | |
| Subscriptions | Yes | OCA `subscription_oca` |
| Loyalty programs, coupons | Yes | Odoo `loyalty` |
| POS | Yes | Odoo `point_of_sale` |

## Assets

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Asset register, categories, depreciation schedules, disposal | Yes | OCA `account_asset_management` |
| Asset maintenance, maintenance teams/logs | Yes | Odoo `maintenance`, OCA `maintenance_plan` |
| Asset movement, asset shift allocation | Partly (movements via maintenance equipment location/employee); shift allocation not included | |

## Buying

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Material request | Yes | OCA `purchase_request` |
| Request for quotation, supplier quotation, purchase order | Yes | Odoo `purchase` (RFQ = draft PO; quotations compared per vendor) |
| Supplier scorecard (criteria, variables, standings, weighting, blocking) | Yes (deviation 2) | **CalERP `calerp_supplier_scorecard`** |
| Supplier-specific items | Yes | **CalERP `calerp_party_items`** |
| Blanket orders | Yes | OCA `sale_blanket_order` (sales); purchase agreements via Odoo `purchase` |

## Selling and CRM

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Lead, opportunity, quotation, sales order, prospects | Yes | Odoo `crm`, `sale_management` |
| Pricing rules, price lists, discounts | Yes | Odoo product pricelists |
| Sales partners and commissions | Yes | OCA `sale_commission_oca` |
| Customer-specific items | Yes | **CalERP `calerp_party_items`** |
| Contracts (with templates and fulfilment) | Yes | **CalERP `calerp_contracts`** |
| Appointments | Not included (Odoo's Appointments app is Enterprise-only) | |
| Sales forecast | Not included | |

## Stock

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Warehouses, items, variants, UoM, batches, serial numbers | Yes | Odoo `stock`, `product` |
| Stock entries, delivery notes, purchase receipts, putaway, pick lists | Yes | Odoo `stock` (pickings, routes, putaway rules) |
| Landed cost voucher | Yes | Odoo `stock_landed_costs` |
| Stock reconciliation | Yes | Odoo inventory adjustments |
| Quality inspection | Yes | OCA `quality_control_oca` |
| Reorder levels | Yes | Odoo replenishment rules |
| Inventory dimensions, delivery trips | Not included | |

## Manufacturing and subcontracting

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| BOM, work orders, workstations, routing, job cards | Yes | Odoo `mrp` (work centres, operations, work orders) |
| Production plan, MRP | Yes | Odoo `mrp` + OCA `mrp_multi_level` |
| Subcontracting (outward) | Yes | Odoo `mrp_subcontracting` |
| Subcontracting inward (you as the subcontractor) | Not included | |
| Repair / service | Yes | Odoo `repair` |

## Projects, support, quality, HR

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Projects, tasks, timesheets, project billing | Yes | Odoo `project`, `hr_timesheet`, `sale_timesheet` |
| Issues, service level agreements, warranty claims | Yes | OCA `helpdesk_mgmt`, `helpdesk_mgmt_sla` |
| Quality goals, procedures, reviews, actions, meetings, feedback, non-conformance | Yes | **CalERP `calerp_quality_management`** |
| Employees, departments | Yes | Odoo `hr` (payroll is HRMS in ERPNext and Enterprise in Odoo: not included) |
| Vehicles | Yes | Odoo `fleet` |

## Platform

| ERPNext feature | CalERP | Provided by |
| --- | --- | --- |
| Workspace home with number cards and charts | Yes | **CalERP `calerp_dashboard`** |
| Role-based permissions, read-only roles | Yes | Odoo groups + **CalERP Auditor/Manager roles** |
| Branding, print formats, email templates | Yes | **CalERP `calerp_theme`** |
| India regional setup | Yes | **CalERP `calerp`** installer |
| Telephony, EDI, YouTube interactions, Plaid bank sync | Not included | |

## Documented deviations from ERPNext behaviour

1. **Invoice discounting accounting.** ERPNext moves discounted receivables into a separate "unpaid discounted" account on disbursement and back on settlement. CalERP posts only the cash movements (Dr Bank + Dr Charges / Cr Short-term Loan on disbursement; Dr Loan / Cr Bank on settlement) and flags the invoices as discounted. The receivables stay in the debtor account so the customer's open items and payment matching keep working normally in Odoo. The loan is visible as a liability throughout.
2. **Supplier scorecard variables.** Variables are computed from purchase order lines and receipts (18 variables: ordered/received/accepted/rejected quantities and costs, on-time and late shipments and days, and so on). ERPNext's supplier-quotation-based variables (RFQ response counts) are not included because Odoo has no separate supplier-quotation document.
3. **Approval rules** block *confirming/posting* instead of *submitting*, because Odoo documents have no separate submit step. The rule options (grand total, average/customer/product/category discount, per user, per group, approver user/group) follow ERPNext's Authorization Rule.
4. **Party-specific items** support products and product categories. ERPNext also allows "Brand"; Odoo Community has no brand field on products.
5. **Contracts** party types are Customer, Supplier and Employee (ERPNext's three).
