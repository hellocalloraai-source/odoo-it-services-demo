from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    calerp_product_name = fields.Char(
        string="Product Name",
        default="CalERP",
        help="Name shown in the browser title, login page, emails and reports.",
    )
    calerp_tagline = fields.Char(
        string="Tagline",
        default="Intelligent Business Management Platform",
    )
    calerp_support_email = fields.Char(string="Support Email")
