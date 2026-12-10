from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    calerp_is_discounted = fields.Boolean(string="Discounted", copy=False, readonly=True,
                                          help="The invoice is financed under an active invoice discounting.")
    calerp_discounting_line_ids = fields.One2many("calerp.invoice.discounting.line", "invoice_id")

    def _calerp_update_discounted(self):
        for move in self.sudo():
            move.calerp_is_discounted = bool(move.calerp_discounting_line_ids.filtered(
                lambda l: l.discounting_id.state in ("sanctioned", "disbursed")))
