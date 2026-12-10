from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CalerpQualityProcedure(models.Model):
    _name = "calerp.quality.procedure"
    _description = "Quality Procedure"
    _inherit = ["mail.thread"]
    _parent_name = "parent_id"
    _parent_store = True
    _rec_name = "complete_name"
    _order = "complete_name"

    name = fields.Char(required=True, tracking=True)
    complete_name = fields.Char(compute="_compute_complete_name", store=True, recursive=True)
    parent_id = fields.Many2one("calerp.quality.procedure", string="Parent Procedure", index=True, ondelete="restrict")
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many("calerp.quality.procedure", "parent_id", string="Sub-procedures")
    process_owner_id = fields.Many2one("res.users", string="Process Owner", tracking=True)
    process_line_ids = fields.One2many("calerp.quality.procedure.process", "procedure_id", string="Processes",
                                       copy=True)
    active = fields.Boolean(default=True)

    @api.depends("name", "parent_id.complete_name")
    def _compute_complete_name(self):
        for proc in self:
            proc.complete_name = f"{proc.parent_id.complete_name} / {proc.name}" if proc.parent_id else proc.name

    @api.constrains("parent_id")
    def _check_recursion_parent(self):
        if self._has_cycle():
            raise ValidationError(_("A procedure cannot be its own parent."))


class CalerpQualityProcedureProcess(models.Model):
    _name = "calerp.quality.procedure.process"
    _description = "Quality Procedure Step"
    _order = "sequence, id"

    procedure_id = fields.Many2one("calerp.quality.procedure", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    description = fields.Html(string="Step")
    sub_procedure_id = fields.Many2one("calerp.quality.procedure", string="Sub-procedure")
