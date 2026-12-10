from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class CalerpBankGuarantee(models.Model):
    """Bank guarantees given to or received from a business partner (ERPNext "Bank Guarantee")."""
    _name = "calerp.bank.guarantee"
    _description = "Bank Guarantee"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_end, id"
    _check_company_auto = True

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default="/")
    guarantee_type = fields.Selection([("receiving", "Received from a party"), ("providing", "Provided to a party")],
                                      string="Type", required=True, default="providing", tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    partner_id = fields.Many2one("res.partner", string="Customer / Supplier", required=True, tracking=True)
    sale_order_id = fields.Many2one("sale.order", string="Sales Order", check_company=True)
    purchase_order_id = fields.Many2one("purchase.order", string="Purchase Order", check_company=True)
    amount = fields.Monetary(required=True, tracking=True)
    date_start = fields.Date(string="Start Date", required=True, default=fields.Date.context_today, tracking=True)
    validity_days = fields.Integer(string="Validity (days)")
    date_end = fields.Date(string="End Date", compute="_compute_date_end", store=True, readonly=False, tracking=True)
    bank_id = fields.Many2one("res.bank", string="Bank")
    journal_id = fields.Many2one("account.journal", string="Bank Account", domain="[('type', '=', 'bank')]",
                                 check_company=True)
    guarantee_number = fields.Char(string="Bank Guarantee Number", tracking=True)
    beneficiary = fields.Char(string="Beneficiary")
    margin_money = fields.Monetary()
    charges = fields.Monetary(string="Bank Charges")
    fixed_deposit_number = fields.Char()
    notes = fields.Html(string="More Information")
    state = fields.Selection([("draft", "Draft"), ("active", "Active"), ("expired", "Expired"),
                              ("released", "Released"), ("cancelled", "Cancelled")],
                             default="draft", required=True, tracking=True, copy=False)
    days_to_expiry = fields.Integer(compute="_compute_days_to_expiry")

    @api.depends("date_start", "validity_days")
    def _compute_date_end(self):
        for bg in self:
            if bg.date_start and bg.validity_days:
                bg.date_end = bg.date_start + relativedelta(days=bg.validity_days)

    @api.depends("date_end")
    def _compute_days_to_expiry(self):
        today = fields.Date.context_today(self)
        for bg in self:
            bg.days_to_expiry = (bg.date_end - today).days if bg.date_end else 0

    @api.constrains("amount", "date_start", "date_end", "sale_order_id", "purchase_order_id", "guarantee_type")
    def _check_values(self):
        for bg in self:
            if bg.amount <= 0:
                raise ValidationError(_("The guarantee amount must be above zero."))
            if bg.date_end and bg.date_end < bg.date_start:
                raise ValidationError(_("The end date cannot be before the start date."))
            if bg.guarantee_type == "receiving" and bg.purchase_order_id:
                raise ValidationError(_("A guarantee received from a party is linked to a sales order."))
            if bg.guarantee_type == "providing" and bg.sale_order_id:
                raise ValidationError(_("A guarantee provided to a party is linked to a purchase order."))

    @api.onchange("sale_order_id", "purchase_order_id")
    def _onchange_order(self):
        order = self.sale_order_id or self.purchase_order_id
        if order:
            self.partner_id = order.partner_id
            if not self.amount:
                self.amount = order.amount_total

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.bank.guarantee") or "/"
        return super().create(vals_list)

    def action_activate(self):
        for bg in self:
            if not bg.guarantee_number:
                raise UserError(_("Enter the bank guarantee number before activating %s.", bg.name))
            if not bg.date_end:
                raise UserError(_("Enter the end date or validity of %s.", bg.name))
        self.write({"state": "active"})

    def action_release(self):
        self.write({"state": "released"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_draft(self):
        self.write({"state": "draft"})

    @api.model
    def _cron_expiry(self):
        """Expire guarantees past their end date and remind owners 30 days ahead."""
        today = fields.Date.context_today(self)
        self.search([("state", "=", "active"), ("date_end", "<", today)]).write({"state": "expired"})
        soon = self.search([("state", "=", "active"), ("date_end", "=", today + relativedelta(days=30))])
        for bg in soon:
            bg.activity_schedule("mail.mail_activity_data_todo", user_id=(bg.create_uid or self.env.user).id,
                                 date_deadline=bg.date_end,
                                 summary=_("Bank guarantee %s expires in 30 days", bg.guarantee_number or bg.name))
