# CalERP user and administrator guide

## Signing in and finding your way

- After signing in you land on the **Dashboard**. It shows live figures for the areas you have access to. Click any tile to open the matching list (for example *Overdue receivables* opens the overdue customer invoices). **Refresh** reloads the figures.
- The grid icon at the top left opens the app menu. CalERP-specific screens live in each app's menus (listed below) and in the **CalERP** app.

## Roles and access

Give each person only the access they need: *Settings* > *Users & Companies* > *Users* > open the user > *Access Rights*.

| Person | Give them |
| --- | --- |
| Sales executive | Sales: *User: Own Documents Only*; CRM; Invoicing: none or *Billing* |
| Sales manager | Sales: *Administrator* (also manages customer-specific items) |
| Purchase officer | Purchase: *User* |
| Purchase manager | Purchase: *Administrator* (also manages supplier scorecards and supplier-specific items) |
| Storekeeper | Inventory: *User* |
| Production planner | Manufacturing: *User* |
| Accountant | Invoicing/Accounting: *Accountant* or *Billing Administrator* |
| Quality team | Quality: *User*; quality lead gets *Manager* |
| Auditor / CA | **CalERP: Auditor**. Read-only access to accounting, sales, purchase and inventory documents. Auditors cannot create, edit or delete anything. |
| Owner / ERP admin | **CalERP: Manager** and *Settings* (Administration) |

Users with the HR or Employees role see employee contracts; sales users see customer contracts and purchase users see supplier contracts. CalERP Managers see all contracts.

### Two-factor authentication

Every user can turn on two-factor authentication in *My Preferences* > *Account Security*. Turn it on for all administrators and accountants.

## CalERP settings

*CalERP* > *Configuration* > *Settings* (or *Settings* > *CalERP*): product name, tagline and support email used in the interface, emails and PDF reports. Upload the company logo in *Settings* > *Companies*: it is used on the login page and documents.

## Approval rules (authorization limits)

*CalERP* > *Configuration* > *Approval Rules*.

A rule says: "for this **document** (sales order, purchase order, customer invoice or vendor bill), when the **grand total** or a **discount** (average, customer, product or category) is above this **value**, it needs approval from this **user or group**". A rule can apply to everyone, to one user, or to one group, and can be limited to one customer/supplier, product or category.

How it works:

1. Someone confirms an order or posts an invoice that crosses a limit. CalERP stops it and shows who needs to approve.
2. They click **Request Approval**. The approvers get a to-do activity and the request is logged in the chatter.
3. An approver opens the document and clicks **Approve** or **Reject**. *Waiting for Approval* filters on the order and invoice lists show what is pending.
4. Once approved, the requester can confirm or post. If the amount changes after approval, the approval lapses and must be requested again.

Rule precedence: a rule for the specific user wins over a group rule, which wins over a rule for everyone. Approvers are never blocked by rules they approve for.

## Supplier scorecards

*Purchase* > *Orders* > *Supplier Scorecards*; setup in *Purchase* > *Configuration* > *Supplier Scorecards*.

1. Create a scorecard for a supplier and choose the scoring period (week, month or year).
2. Criteria come pre-filled (Delivery 40%, Quality 40%, Fulfilment 20%). Weights must total 100. Each criterion's formula uses variables such as `{total_accepted_items}` or `{on_time_shipments}`, computed automatically from purchase orders and receipts.
3. Standings (Very Poor, Poor, Average, Excellent) cover 0–100 without gaps. Each standing can **warn** or **prevent** RFQs and purchase orders, and notify people.
4. A daily job scores past periods. The overall score weights recent periods more. When a supplier falls into a *prevent* standing, new RFQs and purchase orders for it are blocked; a *warn* standing shows a warning when the supplier is picked.

The supplier's contact form has a **Scorecard** button showing the current score and standing.

## Contracts

*CalERP* > *Contracts*; templates in *CalERP* > *Configuration* > *Contract Templates*.

1. Create a contract for a customer, supplier or employee. Optionally pick a template: its terms are filled in with the party's details (placeholders such as `{{ object.partner_id.name }}`).
2. Add fulfilment checklist lines if the contract has deliverables, and link the sales order, purchase order or other document it relates to.
3. **Submit**. The contract is then *Unsigned*, *Active*, *Inactive* (after the end date) or *Cancelled*, updated daily. Once signed, the signature details are locked.
4. Tick fulfilment lines as they are done: the contract shows *Unfulfilled*, *Partially Fulfilled*, *Fulfilled*, or *Lapsed* when the fulfilment deadline passes.
5. Print the contract as a PDF from the *Print* menu.

## Quality management (Quality app)

- **Procedures**: your documented processes, nested as a tree.
- **Goals**: quality objectives with targets and a review frequency (daily, weekly, monthly, quarterly). A daily job creates **Reviews** when they are due.
- **Reviews**: record the measured value per objective; the review passes or fails automatically.
- **Non-conformances** and **Actions**: log problems, assign corrective or preventive actions (assignees get activities), and record resolutions.
- **Meetings**: agendas and minutes for quality meetings.
- **Feedback**: collect customer or supplier ratings from templates; the average rating is calculated.

## Party-specific items

*Sales* > *Configuration* > *Customer-Specific Items* and *Purchase* > *Configuration* > *Supplier-Specific Items*.

List the products or product categories a customer may buy (or a supplier may supply). When a party has at least one rule, product pickers on their quotations, orders, RFQs and purchase orders only show allowed products, and saving any other product is refused. Parties with no rules are unrestricted. Rules on a company apply to all its contacts.

## Treasury (Accounting > Treasury)

**Bank guarantees**: record guarantees given or received (bank, amount, validity, linked order or project). Active guarantees expire automatically after their end date, and the person who recorded the guarantee gets a to-do reminder 30 days before.

**Invoice discounting** (borrowing against receivables):

1. Create a discounting, set the bank account, loan account and charges, and click **Add Open Invoices** (or pick invoices).
2. **Sanction**, then **Disburse**: CalERP posts *Dr Bank, Dr Bank Charges, Cr Short-term Loan*. Invoices are flagged as discounted.
3. When customers pay the bank, **Settle**: CalERP posts *Dr Short-term Loan, Cr Bank*.

## Equity register (Accounting > Equity Register)

1. Create **Share Types** (for example Equity, Preference) and **Shareholders** (each gets a folio number).
2. Record **Share Transfers**: *Issue* (new shares from the company), *Purchase* (buy-back by the company) or *Transfer* (between shareholders), with share numbers, rate and accounts.
3. **Confirm**: issues and buy-backs post a journal entry (Dr Bank, Cr Share Capital, or the reverse). The **Share Register** shows each shareholder's holdings by share number range.
4. **Cancel** reverses the entry; it is blocked if a later transfer depends on those shares.

## Standard apps

Everything else follows standard Odoo 19 Community and OCA behaviour (sales, purchase, inventory, manufacturing, accounting, POS, projects, helpdesk, HR, maintenance). The OCA modules add: financial reports (*Accounting* > *Reporting*), bank statement import and reconciliation, assets, budgets, credit control, partner statements, MIS reports, purchase requests, blanket orders, commissions, subscriptions, multi-level MRP, quality inspections, helpdesk SLAs and maintenance plans.
