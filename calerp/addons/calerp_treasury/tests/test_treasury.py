from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestTreasury(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.customer = cls.env["res.partner"].create({"name": "Treasury Customer"})
        cls.bank = cls.env["account.journal"].search([("type", "=", "bank"), ("company_id", "=", cls.company.id)], limit=1)
        cls.loan_account = cls.env["account.account"].create({
            "name": "Short-term bank loan", "code": "CAL2101", "account_type": "liability_current"})
        cls.charges_account = cls.env["account.account"].create({
            "name": "Bank charges", "code": "CAL6101", "account_type": "expense"})
        cls.product = cls.env["product.product"].create({"name": "Service", "type": "service"})

    def _invoice(self, amount):
        move = self.env["account.move"].create({
            "move_type": "out_invoice", "partner_id": self.customer.id,
            "invoice_date": fields.Date.context_today(self.env.user),
            "invoice_line_ids": [(0, 0, {"product_id": self.product.id, "quantity": 1, "price_unit": amount,
                                         "tax_ids": [(6, 0, [])]})],
        })
        move.action_post()
        return move

    def _discounting(self, invoices, charges=0.0):
        return self.env["calerp.invoice.discounting"].create({
            "journal_id": self.bank.id, "short_term_loan_account_id": self.loan_account.id,
            "bank_charges_account_id": self.charges_account.id, "bank_charges": charges, "loan_period": 90,
            "line_ids": [(0, 0, {"invoice_id": inv.id, "amount": inv.amount_residual}) for inv in invoices],
        })

    def test_full_cycle_posts_balanced_entries(self):
        inv1, inv2 = self._invoice(1000.0), self._invoice(500.0)
        disc = self._discounting(inv1 | inv2, charges=15.0)
        self.assertEqual(disc.total_amount, 1500.0)
        disc.action_sanction()
        self.assertTrue(inv1.calerp_is_discounted and inv2.calerp_is_discounted)
        disc.action_disburse()
        move = disc.disbursement_move_id
        self.assertEqual(move.state, "posted")
        loan_line = move.line_ids.filtered(lambda l: l.account_id == self.loan_account)
        self.assertAlmostEqual(loan_line.credit, 1500.0)
        charge_line = move.line_ids.filtered(lambda l: l.account_id == self.charges_account)
        self.assertAlmostEqual(charge_line.debit, 15.0)
        disc.action_settle()
        self.assertEqual(disc.state, "settled")
        self.assertAlmostEqual(sum(disc.settlement_move_id.line_ids.filtered(
            lambda l: l.account_id == self.loan_account).mapped("debit")), 1500.0)
        self.assertFalse(inv1.calerp_is_discounted)

    def test_cannot_discount_twice(self):
        inv = self._invoice(1000.0)
        self._discounting(inv).action_sanction()
        with self.assertRaises(UserError):
            self._discounting(inv).action_sanction()

    def test_cannot_finance_more_than_outstanding(self):
        inv = self._invoice(1000.0)
        disc = self._discounting(inv)
        disc.line_ids.amount = 1200.0
        with self.assertRaises(UserError):
            disc.action_sanction()

    def test_add_open_invoices(self):
        inv = self._invoice(300.0)
        disc = self._discounting(self.env["account.move"])
        disc.action_add_open_invoices()
        self.assertIn(inv, disc.line_ids.invoice_id)

    def test_bank_guarantee_lifecycle(self):
        bg = self.env["calerp.bank.guarantee"].create({
            "partner_id": self.customer.id, "guarantee_type": "receiving", "amount": 5000.0,
            "date_start": "2026-01-01", "validity_days": 30,
        })
        self.assertEqual(str(bg.date_end), "2026-01-31")
        with self.assertRaises(UserError):
            bg.action_activate()  # no guarantee number yet
        bg.guarantee_number = "BG-123"
        bg.action_activate()
        self.env["calerp.bank.guarantee"]._cron_expiry()
        self.assertEqual(bg.state, "expired")
        with self.assertRaises(ValidationError):
            self.env["calerp.bank.guarantee"].create({"partner_id": self.customer.id, "amount": 0})
