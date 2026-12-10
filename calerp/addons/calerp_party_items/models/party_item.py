from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CalerpPartyItem(models.Model):
    """A rule that limits the products available to one customer or supplier."""

    _name = "calerp.party.item"
    _description = "Party-Specific Item"
    _order = "party_type, partner_id, id"

    party_type = fields.Selection(
        [("customer", "Customer"), ("supplier", "Supplier")],
        required=True,
        default="customer",
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Party",
        required=True,
        index=True,
        ondelete="cascade",
        domain="[('parent_id', '=', False)]",
        help="Rules apply to the commercial entity and all of its contacts.",
    )
    restrict_based_on = fields.Selection(
        [("product", "Product"), ("category", "Product Category")],
        required=True,
        default="product",
    )
    product_tmpl_id = fields.Many2one("product.template", string="Product", ondelete="cascade")
    categ_id = fields.Many2one("product.category", string="Product Category", ondelete="cascade")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)

    _unique_rule = models.Constraint(
        "UNIQUE(party_type, partner_id, restrict_based_on, product_tmpl_id, categ_id)",
        "This party-specific item already exists.",
    )

    @api.depends("party_type", "partner_id", "restrict_based_on", "product_tmpl_id", "categ_id")
    def _compute_display_name(self):
        for rule in self:
            target = rule.product_tmpl_id if rule.restrict_based_on == "product" else rule.categ_id
            rule.display_name = f"{rule.partner_id.display_name or ''} → {target.display_name or ''}"

    @api.constrains("restrict_based_on", "product_tmpl_id", "categ_id")
    def _check_target(self):
        for rule in self:
            if rule.restrict_based_on == "product" and not rule.product_tmpl_id:
                raise ValidationError(_("Select the product this party may use."))
            if rule.restrict_based_on == "category" and not rule.categ_id:
                raise ValidationError(_("Select the product category this party may use."))

    @api.onchange("restrict_based_on")
    def _onchange_restrict_based_on(self):
        if self.restrict_based_on == "product":
            self.categ_id = False
        else:
            self.product_tmpl_id = False

    @api.model
    def _allowed_domain(self, partner, party_type, template_field):
        """Return a product domain for ``partner``, or None when unrestricted.

        :param template_field: path to the product template id on the searched
            model (``"id"`` for product.template, ``"product_tmpl_id"`` for
            product.product).
        """
        partner = partner.commercial_partner_id if partner else partner
        if not partner:
            return None
        rules = self.sudo().search([("partner_id", "=", partner.id), ("party_type", "=", party_type)])
        if not rules:
            return None
        templates = rules.filtered(lambda r: r.restrict_based_on == "product").product_tmpl_id
        categories = rules.filtered(lambda r: r.restrict_based_on == "category").categ_id
        domain = [(template_field, "in", templates.ids)]
        if categories:
            domain = ["|", *domain, ("categ_id", "child_of", categories.ids)]
        return domain

    @api.model
    def _check_lines(self, lines, partner_field, party_type):
        """Raise if any line uses a product its party may not use."""
        cache = {}
        for line in lines:
            if not line.product_id:
                continue
            partner = line[partner_field].commercial_partner_id
            if partner.id not in cache:
                cache[partner.id] = self._allowed_domain(partner, party_type, "product_tmpl_id")
            domain = cache[partner.id]
            if domain is None:
                continue
            allowed = self.env["product.product"].sudo().with_context(active_test=False).search_count(
                [("id", "=", line.product_id.id), *domain], limit=1
            )
            if not allowed:
                raise ValidationError(
                    _(
                        "%(product)s is not in the party-specific items of %(partner)s.",
                        product=line.product_id.display_name,
                        partner=partner.display_name,
                    )
                )
