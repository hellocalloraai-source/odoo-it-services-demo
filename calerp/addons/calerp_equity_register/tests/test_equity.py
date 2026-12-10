from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from ..models import ranges as R


@tagged("post_install", "-at_install")
class TestEquity(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.equity = cls.env["account.account"].create({"name": "Share capital", "code": "CAL3101", "account_type": "equity"})
        cls.bank = cls.env["account.journal"].search([("type", "=", "bank"), ("company_id", "=", cls.env.company.id)], limit=1)
        cls.stype = cls.env["calerp.share.type"].create({"name": "Equity shares"})
        Holder = cls.env["calerp.shareholder"]
        cls.alice = Holder.create({"partner_id": cls.env["res.partner"].create({"name": "Alice"}).id})
        cls.bob = Holder.create({"partner_id": cls.env["res.partner"].create({"name": "Bob"}).id})

    def _t(self, ttype, a, b, rate=10.0, seller=None, buyer=None, date="2026-01-01"):
        return self.env["calerp.share.transfer"].create({
            "transfer_type": ttype, "date": date, "share_type_id": self.stype.id,
            "from_no": a, "to_no": b, "no_of_shares": b - a + 1, "rate": rate,
            "from_shareholder_id": seller and seller.id, "to_shareholder_id": buyer and buyer.id,
            "equity_account_id": self.equity.id, "journal_id": self.bank.id,
        })

    def test_ranges(self):
        self.assertEqual(R.subtract([(1, 100)], 20, 30), [(1, 19), (31, 100)])
        self.assertTrue(R.contains([(1, 10), (11, 20)], 5, 15))
        self.assertTrue(R.overlaps([(1, 10)], 10, 12))

    def test_issue_transfer_buyback(self):
        issue = self._t("issue", 1, 1000, buyer=self.alice)
        issue.action_confirm()
        self.assertEqual(self.alice.total_shares, 1000)
        self.assertAlmostEqual(self.alice.total_amount, 10000.0)
        self.assertEqual(issue.move_id.state, "posted")
        self.assertAlmostEqual(sum(issue.move_id.line_ids.filtered(lambda l: l.account_id == self.equity).mapped("credit")), 10000.0)

        self._t("transfer", 401, 600, seller=self.alice, buyer=self.bob, date="2026-02-01").action_confirm()
        self.assertEqual(self.alice.total_shares, 800)
        self.assertEqual(self.bob.total_shares, 200)
        self.assertEqual(sorted((h.from_no, h.to_no) for h in self.alice.holding_ids), [(1, 400), (601, 1000)])

        buyback = self._t("purchase", 501, 600, seller=self.bob, date="2026-03-01")
        buyback.action_confirm()
        self.assertEqual(self.bob.total_shares, 100)
        self.assertAlmostEqual(sum(buyback.move_id.line_ids.filtered(lambda l: l.account_id == self.equity).mapped("debit")), 1000.0)

        # Bought-back numbers can be issued again
        self._t("issue", 501, 600, buyer=self.alice, date="2026-04-01").action_confirm()
        self.assertEqual(self.alice.total_shares, 900)

    def test_cannot_issue_twice_or_sell_unheld(self):
        self._t("issue", 1, 100, buyer=self.alice).action_confirm()
        with self.assertRaises(UserError):
            self._t("issue", 50, 150, buyer=self.bob).action_confirm()
        with self.assertRaises(UserError):
            self._t("transfer", 1, 10, seller=self.bob, buyer=self.alice).action_confirm()

    def test_cancel_restores_register_and_blocks_dependents(self):
        issue = self._t("issue", 1, 100, buyer=self.alice)
        issue.action_confirm()
        transfer = self._t("transfer", 1, 50, seller=self.alice, buyer=self.bob, date="2026-02-01")
        transfer.action_confirm()
        with self.assertRaises(UserError):
            issue.action_cancel()
        transfer.action_cancel()
        self.assertEqual(self.alice.total_shares, 100)
        self.assertEqual(self.bob.total_shares, 0)
        issue.action_cancel()
        self.assertEqual(self.alice.total_shares, 0)
        self.assertTrue(issue.move_id.reversal_move_ids)

    def test_validations(self):
        with self.assertRaises(ValidationError):
            self.env["calerp.share.transfer"].create({
                "transfer_type": "issue", "share_type_id": self.stype.id, "from_no": 1, "to_no": 10,
                "no_of_shares": 5, "rate": 1, "to_shareholder_id": self.alice.id,
                "equity_account_id": self.equity.id, "journal_id": self.bank.id})
        with self.assertRaises(ValidationError):
            self._t("transfer", 1, 10, seller=self.alice, buyer=self.alice)
        self.assertTrue(self.alice.folio_no.startswith("FOLIO-"))
