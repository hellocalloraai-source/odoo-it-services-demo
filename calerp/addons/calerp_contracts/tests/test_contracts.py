from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


@tagged("post_install", "-at_install")
class TestContracts(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Contract Customer"})
        cls.vendor = cls.env["res.partner"].create({"name": "Contract Vendor"})
        cls.today = fields.Date.context_today(cls.env.user)
        cls.template = cls.env["calerp.contract.template"].create({
            "name": "AMC",
            "contract_terms": "<p>Agreement with {{ object.partner_id.name }}</p>",
            "requires_fulfilment": True,
            "fulfilment_line_ids": [(0, 0, {"requirement": "Quarterly visit"}), (0, 0, {"requirement": "Annual report"})],
        })

    def _contract(self, **vals):
        return self.env["calerp.contract"].create({"party_type": "customer", "partner_id": self.customer.id, **vals})

    def test_template_rendered_and_terms_copied(self):
        c = self._contract(template_id=self.template.id)
        self.assertIn("Contract Customer", c.contract_terms)
        self.assertEqual(len(c.fulfilment_line_ids), 2)
        self.assertTrue(c.name.startswith("CTR/"))

    def test_status_rules(self):
        c = self._contract(date_start=self.today - relativedelta(days=10), date_end=self.today + relativedelta(days=10))
        self.assertEqual(c.status, "unsigned")
        c.write({"is_signed": True, "signee": "R. Sharma", "signed_on": fields.Datetime.now()})
        self.assertEqual(c.status, "active")
        c.date_end = self.today - relativedelta(days=1)
        self.assertEqual(c.status, "inactive")
        c.action_cancel()
        self.assertEqual(c.status, "cancelled")

    def test_fulfilment_rules(self):
        c = self._contract(template_id=self.template.id, fulfilment_deadline=self.today + relativedelta(days=5))
        self.assertEqual(c.fulfilment_status, "unfulfilled")
        c.fulfilment_line_ids[0].fulfilled = True
        self.assertEqual(c.fulfilment_status, "partial")
        c.fulfilment_line_ids.fulfilled = True
        self.assertEqual(c.fulfilment_status, "fulfilled")
        c.fulfilment_line_ids[0].fulfilled = False
        c.fulfilment_deadline = self.today - relativedelta(days=1)
        self.assertEqual(c.fulfilment_status, "lapsed")

    def test_signature_required_fields(self):
        with self.assertRaises(ValidationError):
            self._contract(is_signed=True)

    def test_signed_submitted_contract_is_locked(self):
        c = self._contract(template_id=self.template.id, is_signed=True, signee="A", signed_on=fields.Datetime.now())
        c.action_submit()
        with self.assertRaises(UserError):
            c.write({"is_signed": False})
        with self.assertRaises(UserError):
            c.write({"fulfilment_line_ids": [(0, 0, {"requirement": "New"})]})
        c.write({"fulfilment_line_ids": [(1, c.fulfilment_line_ids[0].id, {"fulfilled": True})]})
        self.assertEqual(c.fulfilment_status, "partial")

    def test_dates_validated(self):
        with self.assertRaises(ValidationError):
            self._contract(date_start=self.today, date_end=self.today - relativedelta(days=1))

    def test_document_party_must_match(self):
        order = self.env["sale.order"].create({"partner_id": self.vendor.id})
        with self.assertRaises(ValidationError):
            self._contract(document_ref=f"sale.order,{order.id}")

    def test_access_by_party_type(self):
        buyer = new_test_user(self.env, login="ctr_buyer", groups="purchase.group_purchase_user")
        self._contract(title="Customer deal")
        supplier_contract = self.env["calerp.contract"].create(
            {"party_type": "supplier", "partner_id": self.vendor.id, "title": "Supply deal"})
        visible = self.env["calerp.contract"].with_user(buyer).search([])
        self.assertEqual(visible, supplier_contract)
