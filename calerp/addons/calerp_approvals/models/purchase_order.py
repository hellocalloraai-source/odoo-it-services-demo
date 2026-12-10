from odoo import models


class PurchaseOrder(models.Model):
    _name = "purchase.order"
    _inherit = ["purchase.order", "calerp.approval.mixin"]

    def _calerp_approval_transaction(self):
        return "purchase.order"

    def _calerp_approval_metrics(self):
        self.ensure_one()
        total = self.currency_id._convert(
            self.amount_total, self.company_id.currency_id, self.company_id,
            self.date_order or self.create_date)
        return {"grand_total": total, "average_discount": 0.0, "partner": self.partner_id, "lines": []}

    def button_confirm(self):
        self._calerp_check_approval()
        return super().button_confirm()
