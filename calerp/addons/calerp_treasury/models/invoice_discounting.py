"""Invoice discounting (ERPNext "Invoice Discounting").

Flow kept from the original: Draft -> Sanctioned -> Disbursed -> Settled, or
Cancelled. An invoice can be in only one sanctioned discounting at a time and
the amount financed cannot exceed what the customer still owes.

Accounting:
* Disbursement: Dr Bank (amount less charges), Dr Bank Charges, Cr Short-term Loan.
* Settlement:   Dr Short-term Loan, Cr Bank.

Deviation (documented): ERPNext also moves each invoice's receivable between
"discounted" receivable accounts while keeping the invoice open. In Odoo a
customer's receivable is matched to the invoice itself, so those reclassification
lines would show as unmatched credits on the customer. CalERP instead flags the
invoice as discounted (visible on the invoice and in filters) and posts only the
cash and loan entries above.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class CalerpInvoiceDiscounting(models.Model):
    _name = "calerp.invoice.discounting"
    _description = "Invoice Discounting"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default="/")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date = fields.Date(string="Posting Date", required=True, default=fields.Date.context_today)
    loan_start_date = fields.Date(required=True, default=fields.Date.context_today)
    loan_period = fields.Integer(string="Loan Period (days)")
    loan_end_date = fields.Date(compute="_compute_loan_end_date", store=True, readonly=False)
    state = fields.Selection([("draft", "Draft"), ("sanctioned", "Sanctioned"), ("disbursed", "Disbursed"),
                              ("settled", "Settled"), ("cancelled", "Cancelled")],
                             default="draft", required=True, tracking=True, copy=False)
    line_ids = fields.One2many("calerp.invoice.discounting.line", "discounting_id", string="Invoices", copy=False)
    total_amount = fields.Monetary(compute="_compute_total", store=True)
    bank_charges = fields.Monetary()
    journal_id = fields.Many2one("account.journal", string="Bank", required=True, check_company=True,
                                 domain="[('type', '=', 'bank')]")
    short_term_loan_account_id = fields.Many2one("account.account", string="Short-term Loan Account",
                                                 required=True, check_company=True)
    bank_charges_account_id = fields.Many2one("account.account", string="Bank Charges Account", check_company=True)
    disbursement_move_id = fields.Many2one("account.move", readonly=True, copy=False)
    settlement_move_id = fields.Many2one("account.move", readonly=True, copy=False)

    @api.depends("loan_start_date", "loan_period")
    def _compute_loan_end_date(self):
        for rec in self:
            if rec.loan_start_date and rec.loan_period:
                rec.loan_end_date = rec.loan_start_date + relativedelta(days=rec.loan_period)

    @api.depends("line_ids.amount")
    def _compute_total(self):
        for rec in self:
            rec.total_amount = sum(rec.line_ids.mapped("amount"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.invoice.discounting") or "/"
        return super().create(vals_list)

    @api.constrains("bank_charges", "total_amount")
    def _check_charges(self):
        for rec in self:
            if rec.bank_charges < 0 or (rec.total_amount and rec.bank_charges > rec.total_amount):
                raise ValidationError(_("Bank charges must be between zero and the amount financed."))

    def _check_lines(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_("Add at least one invoice."))
            for line in rec.line_ids:
                inv = line.invoice_id
                if inv.state != "posted" or inv.move_type != "out_invoice":
                    raise UserError(_("%s is not a posted customer invoice.", inv.display_name))
                if float_compare(line.amount, inv.amount_residual, precision_rounding=rec.currency_id.rounding) > 0:
                    raise UserError(_("%(inv)s: the amount (%(a)s) is more than the customer still owes (%(r)s).",
                                      inv=inv.name, a=line.amount, r=inv.amount_residual))
                other = self.env["calerp.invoice.discounting.line"].search([
                    ("invoice_id", "=", inv.id), ("id", "!=", line.id),
                    ("discounting_id.state", "in", ("sanctioned", "disbursed")),
                ], limit=1)
                if other:
                    raise UserError(_("%(inv)s is already discounted in %(d)s.", inv=inv.name, d=other.discounting_id.name))
            if rec.bank_charges and not rec.bank_charges_account_id:
                raise UserError(_("Set the bank charges account."))

    def action_sanction(self):
        self._check_lines()
        self.write({"state": "sanctioned"})
        self.line_ids.invoice_id._calerp_update_discounted()

    def _make_move(self, ref, lines):
        self.ensure_one()
        move = self.env["account.move"].create({
            "move_type": "entry",
            "journal_id": self.journal_id.id,
            "date": fields.Date.context_today(self),
            "ref": ref,
            "company_id": self.company_id.id,
            "line_ids": [(0, 0, l) for l in lines],
        })
        move.action_post()
        return move

    def action_disburse(self):
        for rec in self:
            if rec.state != "sanctioned":
                raise UserError(_("Only a sanctioned discounting can be disbursed."))
            bank_account = rec.journal_id.default_account_id
            if not bank_account:
                raise UserError(_("The bank journal has no default account."))
            lines = [
                {"account_id": bank_account.id, "name": _("Disbursement %s", rec.name),
                 "debit": rec.total_amount - rec.bank_charges, "credit": 0.0},
                {"account_id": rec.short_term_loan_account_id.id, "name": _("Loan %s", rec.name),
                 "debit": 0.0, "credit": rec.total_amount},
            ]
            if rec.bank_charges:
                lines.append({"account_id": rec.bank_charges_account_id.id, "name": _("Bank charges %s", rec.name),
                              "debit": rec.bank_charges, "credit": 0.0})
            rec.disbursement_move_id = rec._make_move(_("Invoice discounting disbursement %s", rec.name), lines)
            rec.state = "disbursed"

    def action_settle(self):
        for rec in self:
            if rec.state != "disbursed":
                raise UserError(_("Only a disbursed discounting can be settled."))
            bank_account = rec.journal_id.default_account_id
            lines = [
                {"account_id": rec.short_term_loan_account_id.id, "name": _("Loan repaid %s", rec.name),
                 "debit": rec.total_amount, "credit": 0.0},
                {"account_id": bank_account.id, "name": _("Loan repaid %s", rec.name),
                 "debit": 0.0, "credit": rec.total_amount},
            ]
            rec.settlement_move_id = rec._make_move(_("Invoice discounting settlement %s", rec.name), lines)
            rec.state = "settled"
        self.line_ids.invoice_id._calerp_update_discounted()

    def action_cancel(self):
        for rec in self:
            if rec.state in ("disbursed", "settled"):
                raise UserError(_("Reverse the disbursement entry before cancelling %s.", rec.name))
        self.write({"state": "cancelled"})
        self.line_ids.invoice_id._calerp_update_discounted()

    def action_draft(self):
        self.filtered(lambda r: r.state == "cancelled").write({"state": "draft"})

    def action_add_open_invoices(self):
        """Fill the list with the company's open customer invoices not yet discounted."""
        for rec in self:
            if rec.state != "draft":
                continue
            taken = rec.line_ids.invoice_id
            invoices = self.env["account.move"].search([
                ("company_id", "=", rec.company_id.id), ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"), ("payment_state", "in", ("not_paid", "partial")),
                ("calerp_is_discounted", "=", False), ("id", "not in", taken.ids),
            ])
            rec.line_ids = [(0, 0, {"invoice_id": inv.id, "amount": inv.amount_residual}) for inv in invoices]


class CalerpInvoiceDiscountingLine(models.Model):
    _name = "calerp.invoice.discounting.line"
    _description = "Discounted Invoice"

    discounting_id = fields.Many2one("calerp.invoice.discounting", required=True, ondelete="cascade")
    company_id = fields.Many2one(related="discounting_id.company_id")
    currency_id = fields.Many2one(related="discounting_id.currency_id")
    invoice_id = fields.Many2one("account.move", string="Invoice", required=True,
                                 domain="[('move_type', '=', 'out_invoice'), ('state', '=', 'posted'), "
                                        "('payment_state', 'in', ('not_paid', 'partial')), ('company_id', '=', company_id)]")
    partner_id = fields.Many2one(related="invoice_id.partner_id", string="Customer")
    invoice_date = fields.Date(related="invoice_id.invoice_date")
    invoice_date_due = fields.Date(related="invoice_id.invoice_date_due", string="Due Date")
    amount = fields.Monetary(string="Amount Financed", required=True)

    @api.onchange("invoice_id")
    def _onchange_invoice(self):
        if self.invoice_id:
            self.amount = self.invoice_id.amount_residual
