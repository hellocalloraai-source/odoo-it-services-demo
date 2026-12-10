"""Contracts (ERPNext "Contract", reimplemented).

Status rules kept from the original:
* Unsigned until the party has signed (signee and signed date required).
* Signed contracts are Active between their start and end dates, otherwise Inactive.
* Cancelled when cancelled.
* Fulfilment: N/A, Unfulfilled, Partially Fulfilled, Fulfilled, or Lapsed once the
  fulfilment deadline has passed without every requirement being met.
* After submission, a signature cannot be removed or changed and fulfilment
  requirements can be ticked but not added or removed.
* A daily job refreshes statuses as dates pass.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

PARTY_TYPES = [("customer", "Customer"), ("supplier", "Supplier"), ("employee", "Employee")]
DOCUMENT_MODELS = [
    ("sale.order", "Quotation / Sales Order"),
    ("purchase.order", "Purchase Order"),
    ("account.move", "Invoice / Bill"),
    ("project.project", "Project"),
]


class CalerpContract(models.Model):
    _name = "calerp.contract"
    _description = "Contract"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date_start desc, id desc"
    _check_company_auto = True

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default="/")
    title = fields.Char(tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    party_type = fields.Selection(PARTY_TYPES, required=True, default="customer", tracking=True)
    partner_id = fields.Many2one("res.partner", string="Party", tracking=True,
                                 help="The customer or supplier.")
    employee_id = fields.Many2one("hr.employee", string="Employee", tracking=True, check_company=True)
    party_display = fields.Char(string="Party Name", compute="_compute_party_display", store=True)
    user_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user, tracking=True)

    state = fields.Selection(
        [("draft", "Draft"), ("submitted", "Submitted"), ("cancelled", "Cancelled")],
        default="draft", required=True, tracking=True, copy=False)
    status = fields.Selection(
        [("unsigned", "Unsigned"), ("active", "Active"), ("inactive", "Inactive"), ("cancelled", "Cancelled")],
        compute="_compute_status", store=True, tracking=True)
    date_start = fields.Date(string="Start Date", tracking=True)
    date_end = fields.Date(string="End Date", tracking=True)

    template_id = fields.Many2one("calerp.contract.template", string="Template")
    contract_terms = fields.Html(sanitize_attributes=False)

    is_signed = fields.Boolean(string="Signed by Party", tracking=True, copy=False)
    signee = fields.Char(string="Signed By", tracking=True, copy=False)
    signed_on = fields.Datetime(string="Signed On", tracking=True, copy=False)
    signed_by_company_id = fields.Many2one("res.users", string="Signed for Company", readonly=True, copy=False)

    requires_fulfilment = fields.Boolean(tracking=True)
    fulfilment_deadline = fields.Date()
    fulfilment_line_ids = fields.One2many("calerp.contract.fulfilment", "contract_id", copy=True)
    fulfilment_status = fields.Selection(
        [("na", "N/A"), ("unfulfilled", "Unfulfilled"), ("partial", "Partially Fulfilled"),
         ("fulfilled", "Fulfilled"), ("lapsed", "Lapsed")],
        compute="_compute_fulfilment_status", store=True, tracking=True)
    fulfilment_progress = fields.Float(compute="_compute_fulfilment_status", store=True)

    document_ref = fields.Reference(DOCUMENT_MODELS, string="Related Document")

    # ------------------------------------------------------------- computes
    @api.depends("party_type", "partner_id", "employee_id")
    def _compute_party_display(self):
        for contract in self:
            party = contract.employee_id if contract.party_type == "employee" else contract.partner_id
            contract.party_display = party.display_name or False

    @api.depends("state", "is_signed", "date_start", "date_end")
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for contract in self:
            if contract.state == "cancelled":
                contract.status = "cancelled"
            elif not contract.is_signed:
                contract.status = "unsigned"
            elif (not contract.date_start or contract.date_start <= today) and \
                    (not contract.date_end or today <= contract.date_end):
                contract.status = "active"
            else:
                contract.status = "inactive"

    @api.depends("requires_fulfilment", "fulfilment_line_ids.fulfilled", "fulfilment_deadline")
    def _compute_fulfilment_status(self):
        today = fields.Date.context_today(self)
        for contract in self:
            lines = contract.fulfilment_line_ids
            done = len(lines.filtered("fulfilled"))
            contract.fulfilment_progress = 100.0 * done / len(lines) if lines else 0.0
            if not contract.requires_fulfilment:
                contract.fulfilment_status = "na"
                continue
            if lines and done == len(lines):
                status = "fulfilled"
            elif done:
                status = "partial"
            else:
                status = "unfulfilled"
            if status != "fulfilled" and contract.fulfilment_deadline and today > contract.fulfilment_deadline:
                status = "lapsed"
            contract.fulfilment_status = status

    # ---------------------------------------------------------- constraints
    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        for contract in self:
            if contract.date_start and contract.date_end and contract.date_end < contract.date_start:
                raise ValidationError(_("The end date cannot be before the start date."))

    @api.constrains("is_signed", "signee", "signed_on")
    def _check_signature(self):
        for contract in self:
            if contract.is_signed and not (contract.signee and contract.signed_on):
                raise ValidationError(_("Enter who signed and when for a signed contract."))

    @api.constrains("party_type", "partner_id", "employee_id")
    def _check_party(self):
        for contract in self:
            if contract.party_type == "employee" and not contract.employee_id:
                raise ValidationError(_("Choose the employee."))
            if contract.party_type != "employee" and not contract.partner_id:
                raise ValidationError(_("Choose the customer or supplier."))

    @api.constrains("document_ref", "partner_id", "party_type")
    def _check_document_party(self):
        for contract in self:
            doc = contract.document_ref
            if not doc or contract.party_type == "employee" or "partner_id" not in doc._fields:
                continue
            if doc.partner_id and doc.partner_id.commercial_partner_id != contract.partner_id.commercial_partner_id:
                raise ValidationError(_("%(doc)s is for %(p1)s, not %(p2)s.", doc=doc.display_name,
                                        p1=doc.partner_id.display_name, p2=contract.partner_id.display_name))

    # --------------------------------------------------------------- CRUD
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.contract") or "/"
        contracts = super().create(vals_list)
        for contract in contracts.filtered(lambda c: c.template_id and not c.contract_terms):
            contract._apply_template()
        return contracts

    def write(self, vals):
        locked_fields = {"is_signed", "signee", "signed_on"}
        for contract in self.filtered(lambda c: c.state == "submitted" and c.is_signed):
            if locked_fields & set(vals):
                new_signed = vals.get("is_signed", True)
                if not new_signed or ("signee" in vals and vals["signee"] != contract.signee) or \
                        ("signed_on" in vals and fields.Datetime.to_datetime(vals["signed_on"]) != contract.signed_on):
                    raise UserError(_("The signature of a submitted, signed contract cannot be changed. "
                                      "Cancel it and create a new version instead."))
        if "fulfilment_line_ids" in vals and any(c.state == "submitted" for c in self):
            for command in vals["fulfilment_line_ids"]:
                if command[0] in (0, 2, 3, 5, 6):
                    raise UserError(_("Fulfilment requirements cannot be added or removed after submission."))
        return super().write(vals)

    def unlink(self):
        if any(c.state == "submitted" for c in self):
            raise UserError(_("Cancel a submitted contract before deleting it."))
        return super().unlink()

    # ------------------------------------------------------------ actions
    @api.onchange("template_id")
    def _onchange_template_id(self):
        if self.template_id:
            self.requires_fulfilment = self.template_id.requires_fulfilment or self.requires_fulfilment
            if self.template_id.requires_fulfilment and not self.fulfilment_line_ids:
                self.fulfilment_line_ids = [(0, 0, {"requirement": l.requirement})
                                            for l in self.template_id.fulfilment_line_ids]

    def _apply_template(self):
        for contract in self:
            template = contract.template_id
            if not template:
                continue
            vals = {}
            if template.requires_fulfilment:
                vals["requires_fulfilment"] = True
                if not contract.fulfilment_line_ids:
                    vals["fulfilment_line_ids"] = [(0, 0, {"requirement": l.requirement})
                                                   for l in template.fulfilment_line_ids]
            if template.contract_terms:
                vals["contract_terms"] = contract._render_terms(template.contract_terms)
            contract.write(vals)

    def _render_terms(self, terms):
        self.ensure_one()
        rendered = self.env["mail.render.mixin"]._render_template(
            terms, self._name, self.ids, engine="inline_template")
        return rendered[self.id]

    def action_apply_template(self):
        for contract in self:
            if contract.state != "draft":
                raise UserError(_("Only draft contracts can take a template."))
            contract.contract_terms = False
        self._apply_template()
        return True

    def action_submit(self):
        for contract in self:
            if contract.state != "draft":
                continue
            contract.write({"state": "submitted", "signed_by_company_id": self.env.user.id})
        return True

    def action_cancel(self):
        self.write({"state": "cancelled"})
        return True

    def action_reset_draft(self):
        for contract in self:
            if contract.state != "cancelled":
                raise UserError(_("Only cancelled contracts can go back to draft."))
        self.write({"state": "draft", "is_signed": False, "signee": False, "signed_on": False})
        return True

    @api.model
    def _cron_update_status(self):
        contracts = self.search([("state", "!=", "cancelled")])
        contracts._compute_status()
        contracts._compute_fulfilment_status()


class CalerpContractFulfilment(models.Model):
    _name = "calerp.contract.fulfilment"
    _description = "Contract Fulfilment Requirement"
    _order = "sequence, id"

    contract_id = fields.Many2one("calerp.contract", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    requirement = fields.Char(required=True)
    fulfilled = fields.Boolean()
    notes = fields.Char()
