from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _domain_product_id(self):
        base = super()._domain_product_id()
        return f"{base} + [('calerp_customer_party_id', '=', order_partner_id)]"

    @api.constrains("product_id", "order_partner_id")
    def _calerp_check_party_items(self):
        self.env["calerp.party.item"]._check_lines(self, "order_partner_id", "customer")


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    product_id = fields.Many2one(
        domain="[('purchase_ok', '=', True), ('calerp_supplier_party_id', '=', partner_id)]"
    )

    @api.constrains("product_id", "partner_id")
    def _calerp_check_party_items(self):
        self.env["calerp.party.item"]._check_lines(self, "partner_id", "supplier")


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.constrains("partner_id")
    def _calerp_check_party_items(self):
        self.env["calerp.party.item"]._check_lines(self.order_line, "order_partner_id", "customer")


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.constrains("partner_id")
    def _calerp_check_party_items(self):
        self.env["calerp.party.item"]._check_lines(self.order_line, "partner_id", "supplier")
