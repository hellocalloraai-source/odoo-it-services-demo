from odoo import _, api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    calerp_scorecard_ids = fields.One2many("calerp.supplier.scorecard", "partner_id")
    calerp_scorecard_id = fields.Many2one("calerp.supplier.scorecard", compute="_compute_calerp_scorecard",
                                          search="_search_calerp_scorecard_id", string="Supplier Scorecard")
    calerp_supplier_score = fields.Float(related="calerp_scorecard_id.score", string="Supplier Score")
    calerp_supplier_standing = fields.Char(related="calerp_scorecard_id.standing", string="Supplier Standing")

    @api.depends("calerp_scorecard_ids", "commercial_partner_id.calerp_scorecard_ids")
    def _compute_calerp_scorecard(self):
        for partner in self:
            partner.calerp_scorecard_id = (partner.calerp_scorecard_ids
                                           or partner.commercial_partner_id.calerp_scorecard_ids)[:1]

    def _search_calerp_scorecard_id(self, operator, value):
        # A partner is governed by its own scorecard or by its company's.
        cards = self.env["calerp.supplier.scorecard"]._search([("id", operator, value)])
        return ["|", ("calerp_scorecard_ids", "in", cards), ("commercial_partner_id.calerp_scorecard_ids", "in", cards)]

    def _calerp_scorecard_flags(self):
        """Return the scorecard governing this supplier, if any."""
        self.ensure_one()
        return self.calerp_scorecard_id

    def action_calerp_open_scorecard(self):
        self.ensure_one()
        card = self.calerp_scorecard_id
        return {
            "type": "ir.actions.act_window",
            "name": _("Supplier Scorecard"),
            "res_model": "calerp.supplier.scorecard",
            "views": [[False, "form"]],
            "res_id": card.id,
            "context": {"default_partner_id": self.commercial_partner_id.id},
        }
