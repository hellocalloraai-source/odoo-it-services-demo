"""Approval rules (ERPNext "Authorization Rule", reimplemented for Odoo).

Behaviour kept from the original:
* A rule names a transaction, what it is based on, and a threshold value.
* When the document's figure is at or above the threshold, only the approving
  user, or members of the approving group, may confirm it.
* Rules can be limited to one user ("applies to user") or one group
  ("applies to group"); otherwise they apply to everyone.
* Precedence: rules for the current user replace role rules and global rules of
  the same basis; role rules replace global rules of the same basis. Product and
  category discount rules always apply on top.
* Discount rules are not allowed on purchase documents and must be 0 to 100.

Improvement over the original (documented in docs/FEATURE_MAP.md): instead of
only blocking, a user can request approval; the approver approves the document
and anyone may then confirm it, as long as the total does not change.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

TRANSACTIONS = [
    ("sale.order", "Sales Order"),
    ("purchase.order", "Purchase Order"),
    ("out_invoice", "Customer Invoice"),
    ("in_invoice", "Vendor Bill"),
]
BASED_ON = [
    ("grand_total", "Grand Total"),
    ("average_discount", "Average Discount (%)"),
    ("customer_discount", "Customer Discount (%)"),
    ("product_discount", "Product Discount (%)"),
    ("category_discount", "Product Category Discount (%)"),
]
DISCOUNT_BASES = ("average_discount", "customer_discount", "product_discount", "category_discount")
LINE_BASES = ("product_discount", "category_discount")
PURCHASE_TRANSACTIONS = ("purchase.order", "in_invoice")


class CalerpApprovalRule(models.Model):
    _name = "calerp.approval.rule"
    _description = "Approval Rule"
    _order = "transaction, based_on, value"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company", string="Company",
        help="Leave empty to apply the rule in every company.",
    )
    transaction = fields.Selection(TRANSACTIONS, required=True)
    based_on = fields.Selection(BASED_ON, required=True, default="grand_total")
    value = fields.Float(
        string="Limit", required=True, default=0.0,
        help="Approval is needed when the document's figure is at or above this value. "
             "For totals this is in company currency; for discounts it is a percentage.",
    )
    partner_id = fields.Many2one("res.partner", string="Customer")
    product_id = fields.Many2one("product.product", string="Product")
    categ_id = fields.Many2one("product.category", string="Product Category")
    applies_to_user_id = fields.Many2one(
        "res.users", string="Applies to User",
        help="Only check documents confirmed by this user.",
    )
    applies_to_group_id = fields.Many2one(
        "res.groups", string="Applies to Group",
        help="Only check documents confirmed by members of this group.",
    )
    approver_user_id = fields.Many2one("res.users", string="Approving User")
    approver_group_id = fields.Many2one("res.groups", string="Approving Group")

    _value_positive = models.Constraint("CHECK(value >= 0)", "The limit cannot be negative.")

    @api.depends("transaction", "based_on", "value", "partner_id", "product_id", "categ_id")
    def _compute_name(self):
        tx = dict(TRANSACTIONS)
        basis = dict(BASED_ON)
        for rule in self:
            target = rule.partner_id or rule.product_id or rule.categ_id
            parts = [tx.get(rule.transaction, ""), basis.get(rule.based_on, "")]
            if target:
                parts.append(target.display_name)
            limit = f"{rule.value:g}%" if rule.based_on in DISCOUNT_BASES else f"{rule.value:,.2f}"
            rule.name = " · ".join(p for p in parts if p) + f" ≥ {limit}"

    @api.constrains("approver_user_id", "approver_group_id", "applies_to_user_id",
                    "applies_to_group_id", "transaction", "based_on", "value",
                    "partner_id", "product_id", "categ_id")
    def _check_rule(self):
        for rule in self:
            if not rule.approver_user_id and not rule.approver_group_id:
                raise ValidationError(_("Set an approving user or an approving group."))
            if rule.applies_to_user_id and rule.applies_to_user_id == rule.approver_user_id:
                raise ValidationError(_("The approving user cannot be the user the rule applies to."))
            if rule.applies_to_group_id and rule.applies_to_group_id == rule.approver_group_id:
                raise ValidationError(_("The approving group cannot be the group the rule applies to."))
            if rule.transaction in PURCHASE_TRANSACTIONS and rule.based_on in DISCOUNT_BASES:
                raise ValidationError(_("Discount-based approval cannot be used on purchase documents."))
            if rule.based_on in DISCOUNT_BASES and not 0 <= rule.value <= 100:
                raise ValidationError(_("A discount limit must be between 0 and 100."))
            if rule.based_on == "customer_discount" and not rule.partner_id:
                raise ValidationError(_("Choose the customer for a customer discount rule."))
            if rule.based_on == "product_discount" and not rule.product_id:
                raise ValidationError(_("Choose the product for a product discount rule."))
            if rule.based_on == "category_discount" and not rule.categ_id:
                raise ValidationError(_("Choose the category for a category discount rule."))
            duplicate = self.search_count([
                ("id", "!=", rule.id),
                ("transaction", "=", rule.transaction),
                ("based_on", "=", rule.based_on),
                ("value", "=", rule.value),
                ("company_id", "=", rule.company_id.id),
                ("partner_id", "=", rule.partner_id.id),
                ("product_id", "=", rule.product_id.id),
                ("categ_id", "=", rule.categ_id.id),
                ("applies_to_user_id", "=", rule.applies_to_user_id.id),
                ("applies_to_group_id", "=", rule.applies_to_group_id.id),
                ("approver_user_id", "=", rule.approver_user_id.id),
                ("approver_group_id", "=", rule.approver_group_id.id),
            ])
            if duplicate:
                raise ValidationError(_("An identical approval rule already exists."))

    # ------------------------------------------------------------ evaluation
    def _user_is_approver(self, user):
        self.ensure_one()
        if self.approver_user_id and self.approver_user_id == user:
            return True
        return bool(self.approver_group_id and self.approver_group_id in user.all_group_ids)

    def _approver_names(self):
        names = []
        for rule in self:
            if rule.approver_group_id:
                names.append(rule.approver_group_id.full_name or rule.approver_group_id.name)
            if rule.approver_user_id:
                names.append(rule.approver_user_id.name)
        return sorted(set(names))

    def _approver_users(self):
        users = self.env["res.users"]
        for rule in self:
            users |= rule.approver_user_id
            if rule.approver_group_id:
                users |= rule.approver_group_id.all_user_ids.filtered(lambda u: not u.share)
        return users

    @api.model
    def _blocking_rules(self, transaction, company, metrics, user):
        """Return the rules that block ``user`` for a document.

        ``metrics`` is a dict with keys ``grand_total``, ``average_discount``,
        ``partner`` and ``lines`` (a list of dicts with ``product``, ``categ``
        and ``discount``).
        """
        rules = self.sudo().search([
            ("transaction", "=", transaction),
            "|", ("company_id", "=", False), ("company_id", "=", company.id),
        ])
        if not rules:
            return self.browse()
        user_groups = user.all_group_ids
        own = rules.filtered(lambda r: r.applies_to_user_id == user)
        by_group = rules.filtered(
            lambda r: not r.applies_to_user_id and r.applies_to_group_id and r.applies_to_group_id in user_groups)
        everyone = rules.filtered(lambda r: not r.applies_to_user_id and not r.applies_to_group_id)

        selected = self.browse()
        covered = set()
        for tier in (own, by_group, everyone):
            tier_bases = set(tier.mapped("based_on"))
            selected |= tier.filtered(lambda r: r.based_on in LINE_BASES or r.based_on not in covered)
            covered |= {b for b in tier_bases if b not in LINE_BASES}

        blocking = self.browse()
        # Document-level bases
        for basis in ("grand_total", "average_discount", "customer_discount"):
            candidates = selected.filtered(lambda r: r.based_on == basis)
            if basis == "customer_discount":
                candidates = candidates.filtered(lambda r: r.partner_id == metrics["partner"].commercial_partner_id)
                figure = metrics["average_discount"]
            else:
                figure = metrics[basis]
            blocking |= self._threshold_rules(candidates, figure, user)
        # Line-level bases: every line is checked on its own
        for line in metrics["lines"]:
            prod_rules = selected.filtered(
                lambda r: r.based_on == "product_discount" and r.product_id == line["product"])
            blocking |= self._threshold_rules(prod_rules, line["discount"], user)
            categ_rules = selected.filtered(
                lambda r: r.based_on == "category_discount" and line["categ"]
                and r.categ_id and line["categ"].parent_path.startswith(r.categ_id.parent_path))
            blocking |= self._threshold_rules(categ_rules, line["discount"], user)
        return blocking

    @api.model
    def _threshold_rules(self, candidates, figure, user):
        """Rules hit by ``figure``: the highest limit reached and every higher limit.

        The user passes if they are an approver on any of them.
        """
        reached = candidates.filtered(lambda r: r.value <= figure + 1e-9)
        if not reached:
            return self.browse()
        top = max(reached.mapped("value"))
        relevant = candidates.filtered(lambda r: r.value >= top - 1e-9)
        if any(rule._user_is_approver(user) for rule in relevant):
            return self.browse()
        return relevant
