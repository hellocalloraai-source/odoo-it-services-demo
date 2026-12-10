from odoo import models


class AccountMove(models.Model):
    _name = "account.move"
    _inherit = ["account.move", "calerp.approval.mixin"]

    def _calerp_approval_transaction(self):
        return self.move_type if self.move_type in ("out_invoice", "in_invoice") else False

    def _calerp_approval_metrics(self):
        self.ensure_one()
        total = abs(self.amount_total_signed)
        if self.move_type == "in_invoice":
            return {"grand_total": total, "average_discount": 0.0, "partner": self.partner_id, "lines": []}
        return self._calerp_discount_metrics(
            self.invoice_line_ids.filtered(lambda l: l.display_type == "product"),
            "quantity", self.partner_id, total)

    def action_post(self):
        self.filtered(lambda m: m.move_type in ("out_invoice", "in_invoice"))._calerp_check_approval()
        return super().action_post()
