from odoo import _, api, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.onchange("partner_id")
    def _onchange_partner_calerp_scorecard(self):
        card = self.partner_id.calerp_scorecard_id if self.partner_id else False
        if not card:
            return None
        if card.prevent_rfqs or card.prevent_pos:
            return {"warning": {
                "title": _("Supplier on hold"),
                "message": _("%(s)s is rated %(st)s (score %(sc)s). New RFQs or orders for this supplier are blocked.",
                             s=self.partner_id.display_name, st=card.standing, sc=card.score),
            }}
        if card.warn_rfqs or card.warn_pos:
            return {"warning": {
                "title": _("Supplier standing"),
                "message": _("%(s)s is rated %(st)s (score %(sc)s). Check before ordering.",
                             s=self.partner_id.display_name, st=card.standing, sc=card.score),
            }}
        return None

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            card = order.partner_id.calerp_scorecard_id
            if card and card.prevent_rfqs:
                raise UserError(_("RFQs for %(s)s are blocked by its supplier scorecard (%(st)s, score %(sc)s).",
                                  s=order.partner_id.display_name, st=card.standing, sc=card.score))
        return orders

    def button_confirm(self):
        for order in self:
            card = order.partner_id.calerp_scorecard_id
            if card and card.prevent_pos:
                raise UserError(_("Purchase orders for %(s)s are blocked by its supplier scorecard (%(st)s, score %(sc)s).",
                                  s=order.partner_id.display_name, st=card.standing, sc=card.score))
        return super().button_confirm()

    def action_rfq_send(self):
        for order in self:
            card = order.partner_id.calerp_scorecard_id
            if card and card.prevent_rfqs:
                raise UserError(_("RFQs for %(s)s are blocked by its supplier scorecard (%(st)s).",
                                  s=order.partner_id.display_name, st=card.standing))
        return super().action_rfq_send()
