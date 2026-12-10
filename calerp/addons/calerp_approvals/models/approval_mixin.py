from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class CalerpApprovalMixin(models.AbstractModel):
    """Adds approval-limit checks to a confirmable document.

    A model using it implements ``_calerp_approval_transaction`` and
    ``_calerp_approval_metrics`` and calls ``_calerp_check_approval`` right
    before it confirms or posts.
    """
    _name = "calerp.approval.mixin"
    _description = "CalERP Approval Mixin"

    calerp_approval_state = fields.Selection(
        [("none", "Not Required"), ("pending", "Waiting for Approval"), ("approved", "Approved")],
        string="Approval", default="none", copy=False, tracking=True,
    )
    calerp_requested_by_id = fields.Many2one("res.users", string="Approval Requested By", copy=False, readonly=True)
    calerp_approved_by_id = fields.Many2one("res.users", string="Approved By", copy=False, readonly=True)
    calerp_approved_on = fields.Datetime(string="Approved On", copy=False, readonly=True)
    calerp_approved_amount = fields.Float(copy=False, readonly=True)
    calerp_approval_needed = fields.Boolean(
        compute="_compute_calerp_approval_needed",
        help="True when the current user cannot confirm this document without approval.",
    )
    calerp_approval_reason = fields.Char(compute="_compute_calerp_approval_needed")
    calerp_can_approve = fields.Boolean(compute="_compute_calerp_approval_needed")

    # ---------------------------------------------------------- to implement
    def _calerp_approval_transaction(self):
        raise NotImplementedError

    def _calerp_approval_metrics(self):
        raise NotImplementedError

    def _calerp_approval_amount(self):
        return self._calerp_approval_metrics()["grand_total"]

    # ------------------------------------------------------------- helpers
    @api.model
    def _calerp_discount_metrics(self, lines, qty_field, partner, grand_total):
        """Shared discount maths for sale, purchase and invoice lines.

        A line's discount is the larger of its discount % and the reduction of
        its price against the product's sales price (as ERPNext does with the
        price list rate).
        """
        list_total = 0.0
        net_total = 0.0
        line_metrics = []
        for line in lines:
            if not line.product_id:
                continue
            qty = line[qty_field]
            price = line.price_unit
            disc = line.discount or 0.0
            reference = line.product_id.lst_price or price
            if reference and price < reference:
                disc = max(disc, 100.0 * (1 - (price * (1 - disc / 100.0)) / reference))
                gross = reference * qty
            else:
                gross = price * qty
            list_total += gross
            net_total += line.price_subtotal
            line_metrics.append({"product": line.product_id, "categ": line.product_id.categ_id, "discount": disc})
        average = 100.0 * (1 - net_total / list_total) if list_total else 0.0
        return {
            "grand_total": grand_total,
            "average_discount": max(average, 0.0),
            "partner": partner,
            "lines": line_metrics,
        }

    def _calerp_blocking_rules(self, user=None):
        self.ensure_one()
        user = user or self.env.user
        transaction = self._calerp_approval_transaction()
        if not transaction:
            return self.env["calerp.approval.rule"]
        return self.env["calerp.approval.rule"]._blocking_rules(
            transaction, self.company_id, self._calerp_approval_metrics(), user)

    def _calerp_approval_still_valid(self):
        self.ensure_one()
        return self.calerp_approval_state == "approved" and float_compare(
            self.calerp_approved_amount, self._calerp_approval_amount(), precision_digits=2) == 0

    @api.depends_context("uid")
    def _compute_calerp_approval_needed(self):
        for record in self:
            rules = record._calerp_blocking_rules() if record.id else record.env["calerp.approval.rule"]
            needed = bool(rules) and not record._calerp_approval_still_valid()
            record.calerp_approval_needed = needed
            record.calerp_approval_reason = (
                _("Needs approval from %(who)s", who=", ".join(rules._approver_names())) if needed else False)
            record.calerp_can_approve = bool(
                record.id and record.calerp_approval_state == "pending"
                and record._calerp_user_can_approve(record._calerp_requester_rules()))

    def _calerp_requester_rules(self):
        """Rules that block the user who asked for approval."""
        self.ensure_one()
        requester = self.calerp_requested_by_id or self.env.user
        transaction = self._calerp_approval_transaction()
        return self.env["calerp.approval.rule"]._blocking_rules(
            transaction, self.company_id, self._calerp_approval_metrics(), requester.with_env(self.env),
        )

    def _calerp_user_can_approve(self, rules, user=None):
        user = user or self.env.user
        return any(rule._user_is_approver(user) for rule in rules)

    # -------------------------------------------------------------- actions
    def _calerp_check_approval(self):
        for record in self:
            rules = record._calerp_blocking_rules()
            if not rules or record._calerp_approval_still_valid():
                continue
            if record.calerp_approval_state == "approved":
                # Approved, but the amount changed afterwards: approval lapses.
                record.calerp_approval_state = "none"
            raise UserError(_(
                "%(doc)s is above your approval limit and needs approval from %(who)s.\n"
                "Use 'Request Approval' to send it to them.",
                doc=record.display_name, who=", ".join(rules._approver_names()),
            ))

    def action_calerp_request_approval(self):
        for record in self:
            rules = record._calerp_blocking_rules()
            if not rules:
                raise UserError(_("%s does not need approval.", record.display_name))
            approvers = rules._approver_users()
            if not approvers:
                raise UserError(_("No active user can approve %s. Ask an administrator to check the approval rules.",
                                  record.display_name))
            record.write({"calerp_approval_state": "pending", "calerp_requested_by_id": self.env.user.id})
            activity_type = self.env.ref("mail.mail_activity_data_todo")
            for approver in approvers:
                record.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary=_("Approval requested"),
                    note=_("%(user)s asks you to approve %(doc)s.", user=self.env.user.name, doc=record.display_name),
                    user_id=approver.id,
                )
            record.message_post(body=Markup("%s") % _(
                "Approval requested from %(who)s.", who=", ".join(approvers.mapped("name"))))
        return True

    def action_calerp_approve(self):
        for record in self:
            if record.calerp_approval_state != "pending":
                raise UserError(_("%s is not waiting for approval.", record.display_name))
            if not record._calerp_user_can_approve(record._calerp_requester_rules()):
                raise UserError(_("You are not an approver for %s.", record.display_name))
            record.write({
                "calerp_approval_state": "approved",
                "calerp_approved_by_id": self.env.user.id,
                "calerp_approved_on": fields.Datetime.now(),
                "calerp_approved_amount": record._calerp_approval_amount(),
            })
            record.activity_feedback(["mail.mail_activity_data_todo"], feedback=_("Approved"))
            record.message_post(body=_("Approved by %s.", self.env.user.name))
        return True

    def action_calerp_reject(self):
        for record in self:
            if record.calerp_approval_state != "pending":
                raise UserError(_("%s is not waiting for approval.", record.display_name))
            if not record._calerp_user_can_approve(record._calerp_requester_rules()):
                raise UserError(_("You are not an approver for %s.", record.display_name))
            record.write({"calerp_approval_state": "none", "calerp_approved_by_id": False,
                          "calerp_approved_on": False, "calerp_approved_amount": 0.0})
            record.activity_feedback(["mail.mail_activity_data_todo"], feedback=_("Rejected"))
            record.message_post(body=_("Approval rejected by %s.", self.env.user.name))
        return True
