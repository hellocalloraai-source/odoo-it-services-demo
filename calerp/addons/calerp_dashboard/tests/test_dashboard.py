from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestDashboard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Dashboard Customer"})
        cls.product = cls.env["product.product"].create({"name": "Consulting", "list_price": 1000.0, "type": "service"})

    def _kpi(self, data, section, key):
        sec = next(s for s in data["sections"] if s["key"] == section)
        return next(k for k in sec["kpis"] if k["key"] == key)

    def test_admin_sees_all_sections(self):
        data = self.env["calerp.dashboard"].get_dashboard_data()
        keys = {s["key"] for s in data["sections"]}
        self.assertTrue({"finance", "sales", "purchase", "inventory", "manufacturing", "projects"} <= keys)

    def test_quotation_counted(self):
        before = self._kpi(self.env["calerp.dashboard"].get_dashboard_data(), "sales", "quotes_open")["value"]
        self.env["sale.order"].create({
            "partner_id": self.partner.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 2})],
        })
        after = self._kpi(self.env["calerp.dashboard"].get_dashboard_data(), "sales", "quotes_open")["value"]
        self.assertEqual(after, before + 1)

    def test_revenue_month_includes_posted_invoice(self):
        data = self.env["calerp.dashboard"].get_dashboard_data()
        before = self._kpi(data, "finance", "revenue_mtd")["value"]
        move = self.env["account.move"].create({
            "move_type": "out_invoice",
            "partner_id": self.partner.id,
            "invoice_date": fields.Date.context_today(self.env.user),
            "invoice_line_ids": [(0, 0, {"product_id": self.product.id, "quantity": 1, "price_unit": 1000.0, "tax_ids": [(6, 0, [])]})],
        })
        move.action_post()
        data = self.env["calerp.dashboard"].get_dashboard_data()
        self.assertAlmostEqual(self._kpi(data, "finance", "revenue_mtd")["value"], before + 1000.0, places=2)
        self.assertEqual(len(data["sections"][0]["chart"]["series"]), 6)

    def test_sections_follow_access(self):
        user = new_test_user(self.env, login="dash_sales", groups="base.group_user,sales_team.group_sale_salesman")
        data = self.env["calerp.dashboard"].with_user(user).get_dashboard_data()
        keys = {s["key"] for s in data["sections"]}
        self.assertIn("sales", keys)
        self.assertNotIn("finance", keys)
        self.assertNotIn("purchase", keys)
