from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    calerp_product_name = fields.Char(
        related="company_id.calerp_product_name", readonly=False
    )
    calerp_tagline = fields.Char(related="company_id.calerp_tagline", readonly=False)
    calerp_support_email = fields.Char(
        related="company_id.calerp_support_email", readonly=False
    )
