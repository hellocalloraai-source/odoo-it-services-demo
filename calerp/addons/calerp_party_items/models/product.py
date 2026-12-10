from odoo import fields, models


class _PartyFilterMixin(models.AbstractModel):
    _name = "calerp.party.item.filter.mixin"
    _description = "Party-specific item search helpers"
    _calerp_template_field = "id"

    calerp_customer_party_id = fields.Many2one(
        "res.partner",
        string="Allowed for Customer",
        compute="_compute_calerp_party_ids",
        search="_search_calerp_customer_party_id",
    )
    calerp_supplier_party_id = fields.Many2one(
        "res.partner",
        string="Allowed for Supplier",
        compute="_compute_calerp_party_ids",
        search="_search_calerp_supplier_party_id",
    )

    def _compute_calerp_party_ids(self):
        # Search-only fields: they exist to filter product pickers.
        self.calerp_customer_party_id = False
        self.calerp_supplier_party_id = False

    def _calerp_party_search(self, operator, value, party_type):
        if operator not in ("=", "in") or not value:
            return [(1, "=", 1)]
        partner_id = value[0] if isinstance(value, (list, tuple)) else value
        partner = self.env["res.partner"].browse(partner_id).exists()
        domain = self.env["calerp.party.item"]._allowed_domain(partner, party_type, self._calerp_template_field)
        return domain if domain is not None else [(1, "=", 1)]

    def _search_calerp_customer_party_id(self, operator, value):
        return self._calerp_party_search(operator, value, "customer")

    def _search_calerp_supplier_party_id(self, operator, value):
        return self._calerp_party_search(operator, value, "supplier")


class ProductTemplate(models.Model):
    _name = "product.template"
    _inherit = ["product.template", "calerp.party.item.filter.mixin"]
    _calerp_template_field = "id"


class ProductProduct(models.Model):
    _name = "product.product"
    _inherit = ["product.product", "calerp.party.item.filter.mixin"]
    _calerp_template_field = "product_tmpl_id"
