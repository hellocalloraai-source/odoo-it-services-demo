import calendar

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

FREQUENCIES = [("none", "None"), ("daily", "Daily"), ("weekly", "Weekly"),
               ("monthly", "Monthly"), ("quarterly", "Quarterly")]
WEEKDAYS = [("0", "Monday"), ("1", "Tuesday"), ("2", "Wednesday"), ("3", "Thursday"),
            ("4", "Friday"), ("5", "Saturday"), ("6", "Sunday")]


class CalerpQualityGoal(models.Model):
    _name = "calerp.quality.goal"
    _description = "Quality Goal"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(string="Goal", required=True, tracking=True)
    procedure_id = fields.Many2one("calerp.quality.procedure", string="Procedure")
    user_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user, tracking=True)
    frequency = fields.Selection(FREQUENCIES, string="Review Frequency", default="none", required=True, tracking=True)
    review_day = fields.Integer(string="Day of Month", default=1,
                                help="Monthly and quarterly reviews are created on this day.")
    weekday = fields.Selection(WEEKDAYS, string="Day of Week", default="0")
    objective_ids = fields.One2many("calerp.quality.goal.objective", "goal_id", string="Objectives", copy=True)
    review_ids = fields.One2many("calerp.quality.review", "goal_id")
    review_count = fields.Integer(compute="_compute_review_count")
    active = fields.Boolean(default=True)

    @api.depends("review_ids")
    def _compute_review_count(self):
        for goal in self:
            goal.review_count = len(goal.review_ids)

    @api.constrains("review_day")
    def _check_day(self):
        for goal in self:
            if not 1 <= goal.review_day <= 31:
                raise ValidationError(_("The day of the month must be between 1 and 31."))

    def _is_review_due(self, today):
        """Whether a scheduled review falls on ``today`` (as ERPNext's daily job decides)."""
        self.ensure_one()
        if self.frequency == "daily":
            return True
        if self.frequency == "weekly":
            return str(today.weekday()) == self.weekday
        if self.frequency in ("monthly", "quarterly"):
            last_day = calendar.monthrange(today.year, today.month)[1]
            due_day = min(self.review_day, last_day)
            if today.day != due_day:
                return False
            return self.frequency == "monthly" or today.month in (1, 4, 7, 10)
        return False

    def action_create_review(self):
        reviews = self.env["calerp.quality.review"]
        for goal in self:
            reviews |= reviews.create({"goal_id": goal.id})
        if len(reviews) == 1:
            return {"type": "ir.actions.act_window", "res_model": "calerp.quality.review",
                    "res_id": reviews.id, "views": [[False, "form"]]}
        return True

    def action_view_reviews(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Reviews"), "res_model": "calerp.quality.review",
                "views": [[False, "list"], [False, "form"]], "domain": [("goal_id", "=", self.id)],
                "context": {"default_goal_id": self.id}}

    @api.model
    def _cron_create_reviews(self):
        today = fields.Date.context_today(self)
        Review = self.env["calerp.quality.review"]
        for goal in self.search([("frequency", "!=", "none")]):
            if goal._is_review_due(today) and not Review.search_count([("goal_id", "=", goal.id), ("date", "=", today)]):
                review = Review.create({"goal_id": goal.id, "date": today})
                if goal.user_id:
                    review.activity_schedule("mail.mail_activity_data_todo", user_id=goal.user_id.id,
                                             summary=_("Quality review due"))


class CalerpQualityGoalObjective(models.Model):
    _name = "calerp.quality.goal.objective"
    _description = "Quality Goal Objective"
    _order = "sequence, id"

    goal_id = fields.Many2one("calerp.quality.goal", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Objective", required=True)
    target = fields.Char()
    uom_id = fields.Many2one("uom.uom", string="Unit")
