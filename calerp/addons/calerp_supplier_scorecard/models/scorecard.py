from dateutil.relativedelta import relativedelta
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

from .scorecard_setup import COLOR_INDEX, STANDING_COLORS, evaluate_formula

PERIODS = [("week", "Weekly"), ("month", "Monthly"), ("year", "Yearly")]
DEFAULT_WEIGHTING = "{total_score} * max(0, min(1, (12 - {period_number}) / 12))"
FLAGS = ("warn_rfqs", "warn_pos", "prevent_rfqs", "prevent_pos")


def period_end(period, start):
    if period == "week":
        return start + relativedelta(days=6)
    if period == "month":
        return start + relativedelta(day=31)
    return start + relativedelta(years=1, days=-1)


class CalerpSupplierScorecard(models.Model):
    _name = "calerp.supplier.scorecard"
    _description = "Supplier Scorecard"
    _inherit = ["mail.thread"]
    _order = "score asc, id"
    _rec_name = "partner_id"

    partner_id = fields.Many2one("res.partner", string="Supplier", required=True, index=True,
                                 tracking=True, ondelete="cascade")
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)
    date_start = fields.Date(string="Score From", required=True,
                             default=lambda self: fields.Date.context_today(self).replace(month=1, day=1),
                             help="Periods are scored from this date onwards.")
    period = fields.Selection(PERIODS, string="Evaluation Period", required=True, default="month")
    weighting_function = fields.Text(
        required=True, default=DEFAULT_WEIGHTING,
        help="How much each past period counts. {period_number} is 0 for the latest period, "
             "{total_score} is that period's score. The default fades out periods older than 12.")
    criteria_line_ids = fields.One2many("calerp.supplier.scorecard.criteria", "scorecard_id", copy=True)
    standing_line_ids = fields.One2many("calerp.supplier.scorecard.standing", "scorecard_id", copy=True)
    period_ids = fields.One2many("calerp.supplier.scorecard.period", "scorecard_id", readonly=True)
    period_count = fields.Integer(compute="_compute_period_count")

    score = fields.Float(readonly=True, default=100.0, tracking=True, aggregator="avg")
    standing = fields.Char(readonly=True, tracking=True)
    standing_color = fields.Selection(STANDING_COLORS, readonly=True)
    color = fields.Integer(compute="_compute_color")
    warn_rfqs = fields.Boolean(readonly=True)
    warn_pos = fields.Boolean(readonly=True)
    prevent_rfqs = fields.Boolean(readonly=True)
    prevent_pos = fields.Boolean(readonly=True)

    _partner_unique = models.Constraint("UNIQUE(partner_id)", "This supplier already has a scorecard.")

    @api.depends("period_ids")
    def _compute_period_count(self):
        for card in self:
            card.period_count = len(card.period_ids)

    @api.depends("standing_color")
    def _compute_color(self):
        for card in self:
            card.color = COLOR_INDEX.get(card.standing_color, 0)

    @api.model
    def default_get(self, fields_list):
        vals = super().default_get(fields_list)
        if "criteria_line_ids" in fields_list and not vals.get("criteria_line_ids"):
            vals["criteria_line_ids"] = [
                (0, 0, {"criteria_id": c.id, "weight": c.weight, "max_score": c.max_score})
                for c in self.env["calerp.scorecard.criteria"].search([("weight", ">", 0)])
            ]
        if "standing_line_ids" in fields_list and not vals.get("standing_line_ids"):
            vals["standing_line_ids"] = [
                (0, 0, s.copy_data()[0] | {"standing_id": s.id})
                for s in self.env["calerp.scorecard.standing"].search([])
            ]
            for cmd in vals["standing_line_ids"]:
                cmd[2].pop("active", None)
        return vals

    @api.constrains("criteria_line_ids")
    def _check_weights(self):
        for card in self:
            total = sum(card.criteria_line_ids.mapped("weight"))
            if card.criteria_line_ids and float_compare(total, 100.0, precision_digits=2):
                raise ValidationError(_("Criteria weights must add up to 100%% (now %s%%).", round(total, 2)))

    @api.constrains("standing_line_ids")
    def _check_standings(self):
        for card in self:
            expected = 0.0
            for line in card.standing_line_ids.sorted("min_grade"):
                if line.min_grade >= line.max_grade:
                    raise ValidationError(_("Standing %s must start below where it ends.", line.name))
                if float_compare(line.min_grade, expected, precision_digits=2):
                    raise ValidationError(_("Standings must cover 0 to 100 with no gaps or overlaps."))
                expected = line.max_grade
            if card.standing_line_ids and float_compare(expected, 100.0, precision_digits=2) < 0:
                raise ValidationError(_("Standings must cover the full range from 0 to 100."))

    @api.constrains("weighting_function")
    def _check_weighting(self):
        for card in self:
            try:
                evaluate_formula(card.weighting_function, {"total_score": 100.0, "period_number": 0})
            except Exception as e:  # noqa: BLE001
                raise ValidationError(_("The weighting function is not valid: %s", e)) from None

    # ------------------------------------------------------------- scoring
    def _create_missing_periods(self):
        """Create and score every complete period from the start date to yesterday."""
        today = fields.Date.context_today(self)
        created = 0
        Period = self.env["calerp.supplier.scorecard.period"]
        for card in self:
            start = card.date_start
            existing = {p.date_start for p in card.period_ids}
            while True:
                end = period_end(card.period, start)
                if end >= today:
                    break
                if start not in existing:
                    Period.create({"scorecard_id": card.id, "date_start": start, "date_end": end})._compute_scores()
                    created += 1
                start = end + relativedelta(days=1)
        return created

    def _compute_total_score(self):
        for card in self:
            periods = card.period_ids.sorted("date_end", reverse=True)
            total = maximum = 0.0
            for number, period in enumerate(periods):
                total += evaluate_formula(card.weighting_function,
                                          {"total_score": period.total_score, "period_number": number})
                maximum += evaluate_formula(card.weighting_function,
                                            {"total_score": 100.0, "period_number": number})
            card.score = round(100.0 * total / maximum, 1) if maximum > 0 else 100.0

    def _apply_standing(self):
        for card in self:
            lines = card.standing_line_ids
            if not lines:
                continue
            top = max(lines.mapped("max_grade"))
            match = lines.filtered(
                lambda s: s.min_grade <= card.score and (card.score < s.max_grade or
                                                         (s.max_grade == top and card.score <= top)))[:1]
            if not match:
                continue
            previous = card.standing
            card.write({
                "standing": match.name,
                "standing_color": match.color,
                **{flag: match[flag] for flag in FLAGS},
            })
            if previous != match.name:
                card._notify_standing(match)

    def _notify_standing(self, line):
        self.ensure_one()
        body = _("%(supplier)s is now rated %(standing)s (score %(score)s).",
                 supplier=self.partner_id.display_name, standing=line.name, score=self.score)
        if line.notify_supplier and self.partner_id.email:
            self.message_post(body=body, partner_ids=self.partner_id.ids,
                              subtype_xmlid="mail.mt_comment", message_type="comment")
        if line.notify_user_id:
            self.activity_schedule("mail.mail_activity_data_todo", user_id=line.notify_user_id.id,
                                   summary=_("Supplier standing changed"), note=body)

    def action_refresh(self):
        self._create_missing_periods()
        self._compute_total_score()
        self._apply_standing()
        return True

    def action_recompute_all(self):
        """Score every period again, for example after receipts were corrected."""
        for card in self:
            card.period_ids._compute_scores()
        return self.action_refresh()

    def action_view_periods(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Scored Periods"),
            "res_model": "calerp.supplier.scorecard.period",
            "views": [[False, "list"], [False, "form"]],
            "domain": [("scorecard_id", "=", self.id)],
            "context": {"default_scorecard_id": self.id},
        }

    @api.model
    def _cron_refresh(self):
        for card in self.search([]):
            try:
                with self.env.cr.savepoint():
                    card.action_refresh()
            except Exception:  # noqa: BLE001 - one bad scorecard must not stop the others
                card.message_post(body=Markup("<b>%s</b>") % _("Automatic scoring failed. Check the criteria formulas."))

    def write(self, vals):
        res = super().write(vals)
        if {"criteria_line_ids", "standing_line_ids", "weighting_function"} & set(vals):
            self._compute_total_score()
            self._apply_standing()
        return res


class CalerpSupplierScorecardCriteria(models.Model):
    _name = "calerp.supplier.scorecard.criteria"
    _description = "Scorecard Criteria Line"

    scorecard_id = fields.Many2one("calerp.supplier.scorecard", required=True, ondelete="cascade")
    criteria_id = fields.Many2one("calerp.scorecard.criteria", required=True, ondelete="restrict")
    weight = fields.Float(string="Weight (%)", required=True)
    max_score = fields.Float(required=True, default=100.0)

    @api.onchange("criteria_id")
    def _onchange_criteria(self):
        if self.criteria_id:
            self.max_score = self.criteria_id.max_score
            if not self.weight:
                self.weight = self.criteria_id.weight


class CalerpSupplierScorecardStandingLine(models.Model):
    _name = "calerp.supplier.scorecard.standing"
    _description = "Scorecard Standing Line"
    _order = "min_grade"

    scorecard_id = fields.Many2one("calerp.supplier.scorecard", required=True, ondelete="cascade")
    standing_id = fields.Many2one("calerp.scorecard.standing", string="Template")
    name = fields.Char(required=True)
    color = fields.Selection(STANDING_COLORS, required=True, default="green")
    min_grade = fields.Float(string="From Score", required=True)
    max_grade = fields.Float(string="To Score", required=True)
    warn_rfqs = fields.Boolean(string="Warn on RFQs")
    warn_pos = fields.Boolean(string="Warn on POs")
    prevent_rfqs = fields.Boolean(string="Block RFQs")
    prevent_pos = fields.Boolean(string="Block POs")
    notify_supplier = fields.Boolean(string="Email Supplier")
    notify_user_id = fields.Many2one("res.users", string="Notify User")


class CalerpSupplierScorecardPeriod(models.Model):
    _name = "calerp.supplier.scorecard.period"
    _description = "Supplier Scorecard Period"
    _order = "date_start desc"

    scorecard_id = fields.Many2one("calerp.supplier.scorecard", required=True, ondelete="cascade", index=True)
    partner_id = fields.Many2one(related="scorecard_id.partner_id", store=True)
    date_start = fields.Date(required=True)
    date_end = fields.Date(required=True)
    total_score = fields.Float(readonly=True)
    variable_line_ids = fields.One2many("calerp.supplier.scorecard.period.variable", "period_id", readonly=True)
    criteria_line_ids = fields.One2many("calerp.supplier.scorecard.period.criteria", "period_id", readonly=True)

    _period_unique = models.Constraint("UNIQUE(scorecard_id, date_start)", "This period is already scored.")

    @api.depends("scorecard_id", "date_start", "date_end")
    def _compute_display_name(self):
        for period in self:
            period.display_name = f"{period.scorecard_id.partner_id.display_name}: {period.date_start} – {period.date_end}"

    @api.constrains("date_start", "date_end", "scorecard_id")
    def _check_overlap(self):
        for period in self:
            if period.date_end < period.date_start:
                raise ValidationError(_("A period cannot end before it starts."))
            if self.search_count([("id", "!=", period.id), ("scorecard_id", "=", period.scorecard_id.id),
                                  ("date_start", "<=", period.date_end), ("date_end", ">=", period.date_start)]):
                raise ValidationError(_("This period overlaps another scored period."))

    def _compute_scores(self):
        Variables = self.env["calerp.scorecard.variable.engine"]
        for period in self:
            card = period.scorecard_id
            values = Variables._compute_all(card.partner_id, period.date_start, period.date_end)
            variable_lines = [(5, 0, 0)] + [
                (0, 0, {"code": code, "name": label, "value": value})
                for code, (label, value) in sorted(values.items())
            ]
            flat = {code: value for code, (label, value) in values.items()}
            criteria_lines = [(5, 0, 0)]
            total = 0.0
            for line in card.criteria_line_ids:
                try:
                    raw = evaluate_formula(line.criteria_id.formula, flat)
                except ZeroDivisionError:
                    raw = 0.0
                except Exception as e:  # noqa: BLE001
                    raise UserError(_("Criteria %(c)s cannot be scored: %(e)s", c=line.criteria_id.name, e=e)) from None
                score = min(line.max_score, max(0.0, raw))
                if line.max_score:
                    total += score * line.weight / line.max_score
                criteria_lines.append((0, 0, {"criteria_id": line.criteria_id.id, "weight": line.weight,
                                              "max_score": line.max_score, "score": score}))
            period.write({"variable_line_ids": variable_lines, "criteria_line_ids": criteria_lines,
                          "total_score": total})


class CalerpSupplierScorecardPeriodVariable(models.Model):
    _name = "calerp.supplier.scorecard.period.variable"
    _description = "Scored Variable"

    period_id = fields.Many2one("calerp.supplier.scorecard.period", required=True, ondelete="cascade")
    code = fields.Char()
    name = fields.Char()
    value = fields.Float()


class CalerpSupplierScorecardPeriodCriteria(models.Model):
    _name = "calerp.supplier.scorecard.period.criteria"
    _description = "Scored Criteria"

    period_id = fields.Many2one("calerp.supplier.scorecard.period", required=True, ondelete="cascade")
    criteria_id = fields.Many2one("calerp.scorecard.criteria")
    weight = fields.Float()
    max_score = fields.Float()
    score = fields.Float()
