from odoo import api, fields, models

FEEDBACK_DOCUMENTS = [
    ("res.partner", "Customer or Supplier"),
    ("sale.order", "Sales Order"),
    ("purchase.order", "Purchase Order"),
    ("project.project", "Project"),
    ("helpdesk.ticket", "Helpdesk Ticket"),
]


class CalerpQualityFeedbackTemplate(models.Model):
    _name = "calerp.quality.feedback.template"
    _description = "Quality Feedback Template"
    _order = "name"

    name = fields.Char(required=True)
    parameter_ids = fields.One2many("calerp.quality.feedback.template.parameter", "template_id", copy=True)
    active = fields.Boolean(default=True)


class CalerpQualityFeedbackTemplateParameter(models.Model):
    _name = "calerp.quality.feedback.template.parameter"
    _description = "Feedback Template Parameter"
    _order = "sequence, id"

    template_id = fields.Many2one("calerp.quality.feedback.template", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Parameter", required=True)


class CalerpQualityFeedback(models.Model):
    _name = "calerp.quality.feedback"
    _description = "Quality Feedback"
    _inherit = ["mail.thread"]
    _order = "create_date desc, id desc"

    name = fields.Char(required=True, copy=False, readonly=True, default="/")
    template_id = fields.Many2one("calerp.quality.feedback.template", required=True)
    partner_id = fields.Many2one("res.partner", string="From")
    document_ref = fields.Reference(selection="_selection_documents", string="About")
    line_ids = fields.One2many("calerp.quality.feedback.line", "feedback_id", string="Rating Lines", copy=True)
    average_rating = fields.Float(compute="_compute_average", store=True, aggregator="avg")

    @api.model
    def _selection_documents(self):
        return [(model, label) for model, label in FEEDBACK_DOCUMENTS if model in self.env]

    @api.depends("line_ids.rating")
    def _compute_average(self):
        for fb in self:
            ratings = [int(l.rating) for l in fb.line_ids if l.rating and l.rating != "0"]
            fb.average_rating = sum(ratings) / len(ratings) if ratings else 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.quality.feedback") or "/"
        records = super().create(vals_list)
        for fb in records.filtered(lambda f: not f.line_ids):
            fb.line_ids = [(0, 0, {"parameter": p.name}) for p in fb.template_id.parameter_ids]
        return records

    @api.onchange("template_id")
    def _onchange_template(self):
        if self.template_id:
            self.line_ids = [(5, 0, 0)] + [(0, 0, {"parameter": p.name}) for p in self.template_id.parameter_ids]


class CalerpQualityFeedbackLine(models.Model):
    _name = "calerp.quality.feedback.line"
    _description = "Quality Feedback Rating"
    _order = "id"

    feedback_id = fields.Many2one("calerp.quality.feedback", required=True, ondelete="cascade")
    parameter = fields.Char(required=True)
    rating = fields.Selection([("0", "Not rated"), ("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5")],
                              default="0", required=True)
    feedback = fields.Text(string="Comments")
