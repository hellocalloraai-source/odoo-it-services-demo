from datetime import datetime, time

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestScorecard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Scorecard Vendor", "is_company": True})
        cls.product = cls.env["product.product"].create({
            "name": "Bearing", "is_storable": True, "standard_price": 10.0,
            "supplier_taxes_id": [(6, 0, [])],
        })
        today = fields.Date.context_today(cls.env.user)
        cls.last_month_start = (today - relativedelta(months=1)).replace(day=1)
        cls.planned = datetime.combine(cls.last_month_start + relativedelta(days=10), time(12, 0))

    def _po(self, qty=10):
        po = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_qty": qty, "price_unit": 10.0,
                                   "date_planned": self.planned, "tax_ids": [(6, 0, [])]})],
        })
        po.button_confirm()
        po.order_line.date_planned = self.planned
        return po

    def _receive(self, po, received_on):
        picking = po.picking_ids
        picking.move_ids.quantity = po.order_line.product_qty
        picking.move_ids.picked = True
        picking.button_validate()
        picking.move_ids.write({"date": received_on})
        return picking

    def _card(self, **vals):
        return self.env["calerp.supplier.scorecard"].create({
            "partner_id": self.vendor.id, "date_start": self.last_month_start, "period": "month", **vals,
        })

    def test_defaults_loaded(self):
        card = self._card()
        self.assertAlmostEqual(sum(card.criteria_line_ids.mapped("weight")), 100.0)
        self.assertEqual(len(card.standing_line_ids), 4)

    def test_on_time_supplier_scores_full(self):
        po = self._po()
        self._receive(po, self.planned - relativedelta(days=1))
        card = self._card()
        card.action_refresh()
        self.assertEqual(card.period_count, 1)
        self.assertAlmostEqual(card.score, 100.0)
        self.assertEqual(card.standing, "Excellent")
        values = {v.code: v.value for v in card.period_ids.variable_line_ids}
        self.assertEqual(values["total_shipments"], 1)
        self.assertEqual(values["on_time_shipment_num"], 1)

    def test_late_supplier_is_blocked(self):
        po = self._po()
        self._receive(po, self.planned + relativedelta(days=5))
        delivery = self.env.ref("calerp_supplier_scorecard.criteria_delivery")
        card = self._card(criteria_line_ids=[(0, 0, {"criteria_id": delivery.id, "weight": 100, "max_score": 100})])
        card.action_refresh()
        self.assertAlmostEqual(card.score, 0.0)
        self.assertEqual(card.standing, "Very Poor")
        self.assertTrue(card.prevent_pos)
        values = {v.code: v.value for v in card.period_ids.variable_line_ids}
        self.assertEqual(values["tot_days_late"], 5)
        with self.assertRaises(UserError):
            self.env["purchase.order"].create({"partner_id": self.vendor.id})

    def test_weights_must_total_100(self):
        delivery = self.env.ref("calerp_supplier_scorecard.criteria_delivery")
        with self.assertRaises(ValidationError):
            self._card(criteria_line_ids=[(0, 0, {"criteria_id": delivery.id, "weight": 50, "max_score": 100})])

    def test_standings_must_be_continuous(self):
        with self.assertRaises(ValidationError):
            self._card(standing_line_ids=[
                (0, 0, {"name": "Low", "color": "red", "min_grade": 0, "max_grade": 40}),
                (0, 0, {"name": "High", "color": "green", "min_grade": 50, "max_grade": 100}),
            ])

    def test_formula_validation(self):
        Criteria = self.env["calerp.scorecard.criteria"]
        with self.assertRaises(ValidationError):
            Criteria.create({"name": "Bad", "formula": "{unknown_variable} * 2"})
        with self.assertRaises(ValidationError):
            Criteria.create({"name": "Div", "formula": "{total_received_items} / {total_ordered} * 100"})
        ok = Criteria.create({"name": "Good", "formula": "{total_received_items} / {total_ordered} * 100 if {total_ordered} else 100"})
        self.assertIn("total_ordered", ok.variable_ids.mapped("code"))

    def test_no_activity_scores_100(self):
        card = self._card()
        card.action_refresh()
        self.assertAlmostEqual(card.score, 100.0)

    def test_partner_search_by_scorecard(self):
        card = self._card()
        contact = self.env["res.partner"].create({"name": "Vendor Contact", "parent_id": self.vendor.id})
        found = self.env["res.partner"].search([("calerp_scorecard_id", "=", card.id)])
        self.assertIn(self.vendor, found)
        self.assertIn(contact, found)
        self.assertEqual(contact.calerp_scorecard_id, card)
