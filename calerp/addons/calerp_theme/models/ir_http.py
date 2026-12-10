from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        company = self.env.company
        info["calerp_product_name"] = company.calerp_product_name or "CalERP"
        return info
