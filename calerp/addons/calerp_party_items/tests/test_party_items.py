from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPartyItems(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.categ_a = cls.env["product.category"].create({"name": "Cat A"})
        cls.categ_a_child = cls.env["product.category"].create({"name": "Cat A child", "parent_id": cls.categ_a.id})
        cls.categ_b = cls.env["product.category"].create({"name": "Cat B"})
        vals = {"sale_ok": True, "purchase_ok": True, "list_price": 10}
        cls.p1 = cls.env["product.product"].create({**vals, "name": "P1", "categ_id": cls.categ_b.id})
        cls.p2 = cls.env["product.product"].create({**vals, "name": "P2", "categ_id": cls.categ_a_child.id})
        cls.p3 = cls.env["product.product"].create({**vals, "name": "P3", "categ_id": cls.categ_b.id})
        cls.customer = cls.env["res.partner"].create({"name": "Restricted Customer", "is_company": True})
        cls.contact = cls.env["res.partner"].create({"name": "Buyer", "parent_id": cls.customer.id})
        cls.free_customer = cls.env["res.partner"].create({"name": "Free Customer"})
        cls.supplier = cls.env["res.partner"].create({"name": "Restricted Supplier"})
        Rule = cls.env["calerp.party.item"]
        Rule.create({"party_type": "customer", "partner_id": cls.customer.id,
                     "restrict_based_on": "product", "product_tmpl_id": cls.p1.product_tmpl_id.id})
        Rule.create({"party_type": "customer", "partner_id": cls.customer.id,
                     "restrict_based_on": "category", "categ_id": cls.categ_a.id})
        Rule.create({"party_type": "supplier", "partner_id": cls.supplier.id,
                     "restrict_based_on": "product", "product_tmpl_id": cls.p3.product_tmpl_id.id})

    def _ids(self, model, partner, field):
        products = (self.p1 | self.p2 | self.p3)
        if model == "product.template":
            products = products.product_tmpl_id
        return set(self.env[model].search([("id", "in", products.ids), (field, "=", partner.id)]).ids)

    def test_search_filters_products(self):
        allowed = {self.p1.id, self.p2.id}
        self.assertEqual(self._ids("product.product", self.customer, "calerp_customer_party_id"), allowed)
        # A contact inherits the rules of its company.
        self.assertEqual(self._ids("product.product", self.contact, "calerp_customer_party_id"), allowed)
        self.assertEqual(
            self._ids("product.template", self.customer, "calerp_customer_party_id"),
            set((self.p1 | self.p2).product_tmpl_id.ids),
        )
        # No rules means no restriction; customer rules do not affect the supplier side.
        self.assertEqual(len(self._ids("product.product", self.free_customer, "calerp_customer_party_id")), 3)
        self.assertEqual(len(self._ids("product.product", self.customer, "calerp_supplier_party_id")), 3)
        self.assertEqual(self._ids("product.product", self.supplier, "calerp_supplier_party_id"), {self.p3.id})

    def test_sale_line_blocked(self):
        order = self.env["sale.order"].create({"partner_id": self.contact.id})
        self.env["sale.order.line"].create({"order_id": order.id, "product_id": self.p2.id})
        with self.assertRaises(ValidationError):
            self.env["sale.order.line"].create({"order_id": order.id, "product_id": self.p3.id})

    def test_changing_customer_rechecks_lines(self):
        order = self.env["sale.order"].create({
            "partner_id": self.free_customer.id,
            "order_line": [(0, 0, {"product_id": self.p3.id})],
        })
        with self.assertRaises(ValidationError):
            order.partner_id = self.customer

    def test_purchase_line_blocked(self):
        po = self.env["purchase.order"].create({"partner_id": self.supplier.id})
        self.env["purchase.order.line"].create({"order_id": po.id, "product_id": self.p3.id})
        with self.assertRaises(ValidationError):
            self.env["purchase.order.line"].create({"order_id": po.id, "product_id": self.p1.id})

    def test_rule_requires_target(self):
        with self.assertRaises(ValidationError):
            self.env["calerp.party.item"].create({
                "party_type": "customer", "partner_id": self.free_customer.id, "restrict_based_on": "category",
            })

    def test_sale_form_loads(self):
        # The extended product domain must be valid in the form view.
        with Form(self.env["sale.order"]) as form:
            form.partner_id = self.customer
            with form.order_line.new() as line:
                line.product_id = self.p1
        self.assertEqual(form.record.order_line.product_id, self.p1)
