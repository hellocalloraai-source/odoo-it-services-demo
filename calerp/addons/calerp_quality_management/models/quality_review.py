from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CalerpQualityReview(models.Model):
    _name = "calerp.quality.review"
    _description = "Quality Review"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(required=True, copy=False, readonly=True, default="/")
    goal_id = fields.Many2one("calerp.quality.goal", required=True, ondelete="restrict", tracking=True)
    procedure_id = fields.Many2one("calerp.quality.procedure", related="goal_id.procedure_id", store=True)
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    line_ids = fields.One2many("calerp.quality.review.line", "review_id", string="Objectives", copy=True)
    status = fields.Selection([("open", "Open"), ("passed", "Passed"), ("failed", "Failed")],
                              compute="_compute_status", store=True, tracking=True)
    additional_info = fields.Html(string="Notes")
    action_ids = fields.One2many("calerp.quality.action", "review_id")
    action_count = fields.Integer(compute="_compute_action_count")

    @api.depends("line_ids.status")
    def _compute_status(self):
        for review in self:
            statuses = review.line_ids.mapped("status")
            if not statuses or any(s not in ("passed", "failed") for s in statuses):
                review.status = "open"
            elif "failed" in statuses:
                review.status = "failed"
            else:
                review.status = "passed"

    @api.depends("action_ids")
    def _compute_action_count(self):
        for review in self:
            review.action_count = len(review.action_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.quality.review") or "/"
        reviews = super().create(vals_list)
        for review in reviews.filtered(lambda r: not r.line_ids):
            review.line_ids = [(0, 0, {"name": o.name, "target": o.target, "uom_id": o.uom_id.id})
                               for o in review.goal_id.objective_ids]
        return reviews

    @api.constrains("line_ids", "goal_id")
    def _check_objectives(self):
        for review in self:
            allowed = set(review.goal_id.objective_ids.mapped("name"))
            for line in review.line_ids:
                if line.name not in allowed:
                    raise ValidationError(_("Objective %(o)s is not part of goal %(g)s.",
                                            o=line.name, g=review.goal_id.name))

    def action_create_action(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window", "res_model": "calerp.quality.action", "views": [[False, "form"]],
            "context": {"default_review_id": self.id, "default_goal_id": self.goal_id.id,
                        "default_procedure_id": self.procedure_id.id, "default_action_type": "corrective"},
        }

    def action_view_actions(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Actions"), "res_model": "calerp.quality.action",
                "views": [[False, "list"], [False, "form"]], "domain": [("review_id", "=", self.id)],
                "context": {"default_review_id": self.id, "default_goal_id": self.goal_id.id}}


class CalerpQualityReviewLine(models.Model):
    _name = "calerp.quality.review.line"
    _description = "Quality Review Objective"
    _order = "id"

    review_id = fields.Many2one("calerp.quality.review", required=True, ondelete="cascade")
    name = fields.Char(string="Objective", required=True)
    target = fields.Char()
    uom_id = fields.Many2one("uom.uom", string="Unit")
    status = fields.Selection([("open", "Open"), ("passed", "Passed"), ("failed", "Failed")],
                              default="open", required=True)
    review = fields.Text(string="Findings")
