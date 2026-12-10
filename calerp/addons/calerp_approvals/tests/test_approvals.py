from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestApprovals(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Rule = cls.env["calerp.approval.rule"]
        cls.salesman = new_test_user(cls.env, login="appr_sales", groups="sales_team.group_sale_salesman_all_leads")
        cls.manager = new_test_user(cls.env, login="appr_mgr", groups="sales_team.group_sale_manager")
        cls.buyer = new_test_user(cls.env, login="appr_buyer", groups="purchase.group_purchase_user")
        cls.customer = cls.env["res.partner"].create({"name": "Approval Customer"})
        cls.vendor = cls.env["res.partner"].create({"name": "Approval Vendor"})
        cls.categ = cls.env["product.category"].create({"name": "Machines"})
        cls.product = cls.env["product.product"].create({
            "name": "Lathe", "list_price": 1000.0, "standard_price": 600.0, "type": "consu",
            "categ_id": cls.categ.id, "taxes_id": [(6, 0, [])], "supplier_taxes_id": [(6, 0, [])],
        })

    def _so(self, qty=1, price=1000.0, discount=0.0, user=None):
        return self.env["sale.order"].with_user(user or self.salesman).create({
            "partner_id": self.customer.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": qty,
                                   "price_unit": price, "discount": discount, "tax_ids": [(6, 0, [])]})],
        })

    def test_below_limit_confirms(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 5000,
                          "approver_group_id": self.env.ref("sales_team.group_sale_manager").id})
        order = self._so(qty=2)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_above_limit_blocks_then_request_and_approve(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 5000,
                          "approver_group_id": self.env.ref("sales_team.group_sale_manager").id})
        order = self._so(qty=10)
        self.assertTrue(order.calerp_approval_needed)
        with self.assertRaises(UserError):
            order.action_confirm()
        order.action_calerp_request_approval()
        self.assertEqual(order.calerp_approval_state, "pending")
        self.assertTrue(order.activity_ids.filtered(lambda a: a.user_id == self.manager))
        # The salesman cannot approve their own request
        with self.assertRaises(UserError):
            order.action_calerp_approve()
        order.with_user(self.manager).action_calerp_approve()
        self.assertEqual(order.calerp_approval_state, "approved")
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_approval_lapses_when_amount_changes(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 5000,
                          "approver_group_id": self.env.ref("sales_team.group_sale_manager").id})
        order = self._so(qty=10)
        order.action_calerp_request_approval()
        order.with_user(self.manager).action_calerp_approve()
        order.order_line.product_uom_qty = 20
        with self.assertRaises(UserError):
            order.action_confirm()

    def test_approver_confirms_directly(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 5000,
                          "approver_group_id": self.env.ref("sales_team.group_sale_manager").id})
        order = self._so(qty=10, user=self.manager)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_average_discount_rule(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "average_discount", "value": 10,
                          "approver_user_id": self.manager.id})
        small = self._so(discount=5)
        small.action_confirm()
        big = self._so(discount=15)
        with self.assertRaises(UserError):
            big.action_confirm()

    def test_price_cut_counts_as_discount(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "average_discount", "value": 10,
                          "approver_user_id": self.manager.id})
        order = self._so(price=800.0)  # 20% under the sales price
        with self.assertRaises(UserError):
            order.action_confirm()

    def test_category_discount_rule(self):
        self.Rule.create({"transaction": "sale.order", "based_on": "category_discount", "value": 20,
                          "categ_id": self.categ.id, "approver_user_id": self.manager.id})
        self._so(discount=10).action_confirm()
        with self.assertRaises(UserError):
            self._so(discount=25).action_confirm()

    def test_user_rule_overrides_global(self):
        """A rule for this user replaces the global rule of the same basis."""
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 5000,
                          "approver_group_id": self.env.ref("sales_team.group_sale_manager").id})
        self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 50000,
                          "applies_to_user_id": self.salesman.id, "approver_user_id": self.manager.id})
        order = self._so(qty=10)  # 10,000: above the global limit, below this user's limit
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_purchase_order_limit(self):
        self.Rule.create({"transaction": "purchase.order", "based_on": "grand_total", "value": 1000,
                          "approver_group_id": self.env.ref("purchase.group_purchase_manager").id})
        po = self.env["purchase.order"].with_user(self.buyer).create({
            "partner_id": self.vendor.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_qty": 5, "price_unit": 600.0,
                                   "tax_ids": [(6, 0, [])]})],
        })
        with self.assertRaises(UserError):
            po.button_confirm()

    def test_invoice_limit(self):
        self.Rule.create({"transaction": "out_invoice", "based_on": "grand_total", "value": 1000,
                          "approver_user_id": self.manager.id})
        accountant = new_test_user(self.env, login="appr_acc", groups="account.group_account_invoice")
        move = self.env["account.move"].with_user(accountant).create({
            "move_type": "out_invoice", "partner_id": self.customer.id,
            "invoice_line_ids": [(0, 0, {"product_id": self.product.id, "quantity": 3, "price_unit": 1000.0,
                                         "tax_ids": [(6, 0, [])]})],
        })
        with self.assertRaises(UserError):
            move.action_post()
        self.assertEqual(move.state, "draft")

    def test_rule_validation(self):
        with self.assertRaises(ValidationError):
            self.Rule.create({"transaction": "purchase.order", "based_on": "average_discount", "value": 10,
                              "approver_user_id": self.manager.id})
        with self.assertRaises(ValidationError):
            self.Rule.create({"transaction": "sale.order", "based_on": "average_discount", "value": 150,
                              "approver_user_id": self.manager.id})
        with self.assertRaises(ValidationError):
            self.Rule.create({"transaction": "sale.order", "based_on": "grand_total", "value": 10})
