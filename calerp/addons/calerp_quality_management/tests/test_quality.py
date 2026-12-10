from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestQuality(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.goal = cls.env["calerp.quality.goal"].create({
            "name": "Fewer returns",
            "frequency": "monthly",
            "review_day": 31,
            "objective_ids": [(0, 0, {"name": "Return rate", "target": "< 1%"}),
                              (0, 0, {"name": "Complaints", "target": "< 5"})],
        })

    def test_review_copies_objectives_and_status(self):
        review = self.env["calerp.quality.review"].create({"goal_id": self.goal.id})
        self.assertEqual(len(review.line_ids), 2)
        self.assertEqual(review.status, "open")
        review.line_ids[0].status = "passed"
        self.assertEqual(review.status, "open")
        review.line_ids[1].status = "passed"
        self.assertEqual(review.status, "passed")
        review.line_ids[1].status = "failed"
        self.assertEqual(review.status, "failed")

    def test_review_rejects_foreign_objective(self):
        review = self.env["calerp.quality.review"].create({"goal_id": self.goal.id})
        with self.assertRaises(ValidationError):
            review.line_ids = [(0, 0, {"name": "Not in goal"})]

    def test_schedule(self):
        # Day 31 falls back to the last day of shorter months
        self.assertTrue(self.goal._is_review_due(date(2026, 2, 28)))
        self.assertFalse(self.goal._is_review_due(date(2026, 2, 27)))
        self.goal.write({"frequency": "quarterly"})
        self.assertTrue(self.goal._is_review_due(date(2026, 4, 30)))
        self.assertFalse(self.goal._is_review_due(date(2026, 5, 31)))
        self.goal.write({"frequency": "weekly", "weekday": "0"})
        self.assertTrue(self.goal._is_review_due(date(2026, 12, 7)))  # a Monday

    def test_cron_creates_one_review_per_day(self):
        self.goal.frequency = "daily"
        Review = self.env["calerp.quality.review"]
        Goal = self.env["calerp.quality.goal"]
        Goal._cron_create_reviews()
        Goal._cron_create_reviews()
        self.assertEqual(Review.search_count([("goal_id", "=", self.goal.id)]), 1)

    def test_action_completes_with_resolutions(self):
        action = self.env["calerp.quality.action"].create({
            "action_type": "corrective",
            "resolution_ids": [(0, 0, {"problem": "Late packing", "user_id": self.env.user.id})],
        })
        self.assertEqual(action.status, "open")
        self.assertTrue(action.activity_ids)
        action.resolution_ids.status = "completed"
        self.assertEqual(action.status, "completed")

    def test_procedure_tree(self):
        parent = self.env["calerp.quality.procedure"].create({"name": "Purchasing"})
        child = self.env["calerp.quality.procedure"].create({"name": "Inspection", "parent_id": parent.id})
        self.assertEqual(child.complete_name, "Purchasing / Inspection")
        with self.assertRaises(UserError):
            parent.parent_id = child

    def test_feedback_average(self):
        template = self.env["calerp.quality.feedback.template"].create({
            "name": "Service", "parameter_ids": [(0, 0, {"name": "Speed"}), (0, 0, {"name": "Courtesy"})]})
        fb = self.env["calerp.quality.feedback"].create({"template_id": template.id})
        fb.line_ids[0].rating = "4"
        fb.line_ids[1].rating = "2"
        self.assertAlmostEqual(fb.average_rating, 3.0)

    def test_non_conformance_notifies_owner(self):
        proc = self.env["calerp.quality.procedure"].create({"name": "Dispatch", "process_owner_id": self.env.user.id})
        nc = self.env["calerp.quality.non.conformance"].create({"subject": "Wrong label", "procedure_id": proc.id})
        self.assertTrue(nc.activity_ids)
        nc.action_resolve()
        self.assertEqual(nc.status, "resolved")
