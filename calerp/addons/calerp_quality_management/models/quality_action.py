from odoo import api, fields, models


class CalerpQualityAction(models.Model):
    _name = "calerp.quality.action"
    _description = "Quality Action"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(required=True, copy=False, readonly=True, default="/")
    action_type = fields.Selection([("corrective", "Corrective"), ("preventive", "Preventive")],
                                   string="Type", required=True, default="corrective", tracking=True)
    date = fields.Date(default=fields.Date.context_today, required=True)
    goal_id = fields.Many2one("calerp.quality.goal", string="Goal")
    procedure_id = fields.Many2one("calerp.quality.procedure", string="Procedure")
    review_id = fields.Many2one("calerp.quality.review", string="Review")
    feedback_id = fields.Many2one("calerp.quality.feedback", string="Feedback")
    non_conformance_id = fields.Many2one("calerp.quality.non.conformance", string="Non-conformance")
    resolution_ids = fields.One2many("calerp.quality.action.resolution", "action_id", string="Resolutions", copy=True)
    status = fields.Selection([("open", "Open"), ("completed", "Completed")], compute="_compute_status",
                              store=True, tracking=True)

    @api.depends("resolution_ids.status")
    def _compute_status(self):
        for action in self:
            lines = action.resolution_ids
            action.status = "completed" if lines and all(l.status == "completed" for l in lines) else "open"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.quality.action") or "/"
        actions = super().create(vals_list)
        actions._schedule_resolution_activities()
        return actions

    def write(self, vals):
        res = super().write(vals)
        if "resolution_ids" in vals:
            self._schedule_resolution_activities()
        return res

    def _schedule_resolution_activities(self):
        for action in self:
            for line in action.resolution_ids.filtered(lambda l: l.status == "open" and l.user_id and not l.activity_scheduled):
                action.activity_schedule("mail.mail_activity_data_todo", user_id=line.user_id.id,
                                         date_deadline=line.date_deadline or fields.Date.context_today(self),
                                         summary=line.problem[:80] if line.problem else action.name)
                line.activity_scheduled = True


class CalerpQualityActionResolution(models.Model):
    _name = "calerp.quality.action.resolution"
    _description = "Quality Action Resolution"
    _order = "id"

    action_id = fields.Many2one("calerp.quality.action", required=True, ondelete="cascade")
    problem = fields.Text(required=True)
    resolution = fields.Text()
    status = fields.Selection([("open", "Open"), ("completed", "Completed")], default="open", required=True)
    user_id = fields.Many2one("res.users", string="Responsible")
    date_deadline = fields.Date(string="Complete By")
    activity_scheduled = fields.Boolean(copy=False)
