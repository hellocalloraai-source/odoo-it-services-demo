from odoo.tests import TransactionCase, tagged

from ..hooks import setup_india_company


@tagged("post_install", "-at_install")
class TestCalerpInstall(TransactionCase):
    def test_main_company_is_indian(self):
        company = self.env.ref("base.main_company")
        self.assertEqual(company.chart_template, "in")
        self.assertEqual(company.country_id, self.env.ref("base.in"))
        self.assertEqual(company.currency_id, self.env.ref("base.INR"))
        gst = self.env["account.tax"].search([("company_id", "=", company.id), ("name", "ilike", "GST")], limit=1)
        self.assertTrue(gst, "Indian GST taxes should be loaded")

    def test_new_users_start_on_dashboard(self):
        user = self.env["res.users"].create({"name": "New Person", "login": "new.person@example.com"})
        self.assertEqual(user.action_id.id, self.env.ref("calerp_dashboard.action_calerp_dashboard").id)

    def test_setup_never_touches_company_with_entries(self):
        company = self.env["res.company"].create({"name": "Books Co", "country_id": self.env.ref("base.us").id})
        self.env["account.chart.template"].try_loading("generic_coa", company, install_demo=False)
        journal = self.env["account.journal"].search([("company_id", "=", company.id), ("type", "=", "general")], limit=1)
        accounts = self.env["account.account"].search([("company_ids", "in", company.id)], limit=2)
        self.env["account.move"].with_company(company).create({
            "journal_id": journal.id,
            "line_ids": [
                (0, 0, {"account_id": accounts[0].id, "debit": 100}),
                (0, 0, {"account_id": accounts[1].id, "credit": 100}),
            ],
        })
        self.assertFalse(setup_india_company(self.env, company))
        self.assertEqual(company.chart_template, "generic_coa")
