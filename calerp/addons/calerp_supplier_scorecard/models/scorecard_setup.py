import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval

VAR_PATTERN = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
STANDING_COLORS = [
    ("blue", "Blue"), ("green", "Green"), ("yellow", "Yellow"), ("orange", "Orange"), ("red", "Red"),
]
COLOR_INDEX = {"blue": 4, "green": 10, "yellow": 3, "orange": 2, "red": 1}


def evaluate_formula(formula, values):
    """Evaluate a scorecard formula with ``{variable}`` placeholders.

    Unknown variables count as 0, as in ERPNext. Only arithmetic, comparisons,
    ``if``/``else``, ``min`` and ``max`` are available (Odoo's safe_eval).
    """
    statement = (formula or "").replace("\r", " ").replace("\n", " ")
    statement = VAR_PATTERN.sub(lambda m: repr(float(values.get(m.group(1), 0.0))), statement)
    return float(safe_eval(statement, {"min": min, "max": max, "abs": abs, "round": round}))


class CalerpScorecardVariable(models.Model):
    _name = "calerp.scorecard.variable"
    _description = "Supplier Scorecard Variable"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, help="Used in formulas as {code}.")
    description = fields.Text(translate=True)
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint("UNIQUE(code)", "A variable with this code already exists.")


class CalerpScorecardCriteria(models.Model):
    _name = "calerp.scorecard.criteria"
    _description = "Supplier Scorecard Criteria"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    formula = fields.Text(
        required=True,
        help="Python expression using {variables}, for example "
             "({total_accepted_items} / {total_received_items}) * 100 if {total_received_items} else 100",
    )
    max_score = fields.Float(default=100.0, required=True)
    weight = fields.Float(string="Default Weight (%)", default=0.0)
    active = fields.Boolean(default=True)
    variable_ids = fields.Many2many("calerp.scorecard.variable", compute="_compute_variable_ids",
                                    string="Variables Used")

    @api.depends("formula")
    def _compute_variable_ids(self):
        Variable = self.env["calerp.scorecard.variable"]
        for crit in self:
            codes = set(VAR_PATTERN.findall(crit.formula or ""))
            crit.variable_ids = Variable.search([("code", "in", list(codes))]) if codes else Variable

    @api.constrains("formula", "max_score")
    def _check_formula(self):
        for crit in self:
            if crit.max_score <= 0:
                raise ValidationError(_("The maximum score must be above zero."))
            known = set(self.env["calerp.scorecard.variable"].search([]).mapped("code"))
            unknown = set(VAR_PATTERN.findall(crit.formula or "")) - known
            if unknown:
                raise ValidationError(_("Unknown variables in the formula: %s", ", ".join(sorted(unknown))))
            for probe in (1.0, 0.0):
                try:
                    evaluate_formula(crit.formula, {code: probe for code in known})
                except ZeroDivisionError:
                    raise ValidationError(_(
                        "The formula divides by zero when every variable is %(v)s. Guard divisions, "
                        "for example: (a / b) if b else 100", v=probe)) from None
                except Exception as e:  # noqa: BLE001 - report any syntax problem to the user
                    raise ValidationError(_("The formula is not valid: %s", e)) from None


class CalerpScorecardStanding(models.Model):
    _name = "calerp.scorecard.standing"
    _description = "Supplier Scorecard Standing"
    _order = "min_grade"

    name = fields.Char(required=True, translate=True)
    color = fields.Selection(STANDING_COLORS, required=True, default="green")
    min_grade = fields.Float(string="From Score", required=True)
    max_grade = fields.Float(string="To Score", required=True)
    warn_rfqs = fields.Boolean(string="Warn on RFQs")
    warn_pos = fields.Boolean(string="Warn on Purchase Orders")
    prevent_rfqs = fields.Boolean(string="Block RFQs")
    prevent_pos = fields.Boolean(string="Block Purchase Orders")
    notify_supplier = fields.Boolean(string="Email the Supplier")
    notify_user_id = fields.Many2one("res.users", string="Notify User")
    active = fields.Boolean(default=True)
