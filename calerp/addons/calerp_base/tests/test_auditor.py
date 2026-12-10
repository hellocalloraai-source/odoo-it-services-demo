from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestAuditor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.auditor = new_test_user(
            cls.env, login="calerp_auditor", groups="calerp_base.group_calerp_auditor"
        )
        cls.partner = cls.env["res.partner"].create({"name": "Audit Partner"})

    def test_auditor_can_read_sales_orders(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        self.assertEqual(order.with_user(self.auditor).read(["name"])[0]["name"], order.name)

    def test_auditor_cannot_write_sales_orders(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        with self.assertRaises(AccessError):
            order.with_user(self.auditor).write({"note": "changed"})

    def test_auditor_cannot_create_journal_entries(self):
        with self.assertRaises(AccessError):
            self.env["account.move"].with_user(self.auditor).create({"move_type": "entry"})

    def test_company_brand_defaults(self):
        self.assertEqual(self.env.company.calerp_product_name, "CalERP")
