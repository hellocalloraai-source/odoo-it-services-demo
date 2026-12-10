from odoo import api, fields, models


class CalerpQualityNonConformance(models.Model):
    _name = "calerp.quality.non.conformance"
    _description = "Non-conformance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"

    name = fields.Char(required=True, copy=False, readonly=True, default="/")
    subject = fields.Char(required=True, tracking=True)
    procedure_id = fields.Many2one("calerp.quality.procedure", string="Procedure", tracking=True)
    process_owner_id = fields.Many2one(related="procedure_id.process_owner_id", store=True, string="Process Owner")
    user_id = fields.Many2one("res.users", string="Raised By", default=lambda self: self.env.user)
    status = fields.Selection([("open", "Open"), ("resolved", "Resolved"), ("cancelled", "Cancelled")],
                              default="open", required=True, tracking=True)
    details = fields.Html()
    corrective_action = fields.Html()
    preventive_action = fields.Html()
    action_ids = fields.One2many("calerp.quality.action", "non_conformance_id")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.quality.nc") or "/"
        records = super().create(vals_list)
        for nc in records.filtered("process_owner_id"):
            nc.activity_schedule("mail.mail_activity_data_todo", user_id=nc.process_owner_id.id,
                                 summary=nc.subject[:80])
        return records

    def action_resolve(self):
        self.write({"status": "resolved"})

    def action_cancel(self):
        self.write({"status": "cancelled"})

    def action_reopen(self):
        self.write({"status": "open"})

    def action_create_action(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "calerp.quality.action", "views": [[False, "form"]],
                "context": {"default_non_conformance_id": self.id, "default_procedure_id": self.procedure_id.id,
                            "default_action_type": "corrective"}}
