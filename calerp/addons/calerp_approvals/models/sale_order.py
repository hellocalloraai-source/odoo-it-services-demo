from odoo import models


class SaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ["sale.order", "calerp.approval.mixin"]

    def _calerp_approval_transaction(self):
        return "sale.order"

    def _calerp_approval_metrics(self):
        self.ensure_one()
        total = self.currency_id._convert(
            self.amount_total, self.company_id.currency_id, self.company_id,
            self.date_order or self.create_date)
        return self._calerp_discount_metrics(
            self.order_line.filtered(lambda l: not l.display_type),
            "product_uom_qty", self.partner_id, total)

    def action_confirm(self):
        self._calerp_check_approval()
        return super().action_confirm()
