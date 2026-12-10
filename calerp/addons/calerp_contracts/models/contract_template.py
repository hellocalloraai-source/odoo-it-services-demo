from odoo import fields, models


class CalerpContractTemplate(models.Model):
    _name = "calerp.contract.template"
    _description = "Contract Template"
    _order = "name"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    contract_terms = fields.Html(
        sanitize_attributes=False,
        help="Terms copied into new contracts. Placeholders such as {{ object.partner_id.name }}, "
             "{{ object.date_start }} or {{ object.company_id.name }} are filled in from the contract.",
    )
    requires_fulfilment = fields.Boolean()
    fulfilment_line_ids = fields.One2many("calerp.contract.template.line", "template_id", copy=True)


class CalerpContractTemplateLine(models.Model):
    _name = "calerp.contract.template.line"
    _description = "Contract Template Fulfilment Term"
    _order = "sequence, id"

    template_id = fields.Many2one("calerp.contract.template", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    requirement = fields.Char(required=True)
