"""Equity register (ERPNext "Shareholder", "Share Type", "Share Transfer").

Rules kept from the original:
* Issue: new shares go to a shareholder; the numbers must not already be issued.
* Purchase (buy-back): the company buys shares back from a shareholder, who must hold them.
* Transfer: shares move from one shareholder to another; the seller must hold them.
* Number of shares = to number - from number + 1; amount = rate x number of shares.
* Seller and buyer must differ; folio numbers are given automatically.
CalERP addition: issues and buy-backs post the journal entry directly
(bank/asset against equity), and holdings are rebuilt from the confirmed
transfers, so cancelling a transfer restores the register exactly.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

from . import ranges as R


class CalerpShareType(models.Model):
    _name = "calerp.share.type"
    _description = "Share Type"
    _order = "name"

    name = fields.Char(required=True)
    description = fields.Text()


class CalerpShareholder(models.Model):
    _name = "calerp.shareholder"
    _description = "Shareholder"
    _inherit = ["mail.thread"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(related="partner_id.name", store=True)
    partner_id = fields.Many2one("res.partner", required=True, ondelete="restrict", tracking=True)
    folio_no = fields.Char(string="Folio Number", copy=False, readonly=True, default="/")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    holding_ids = fields.One2many("calerp.share.holding", "shareholder_id", string="Holdings", readonly=True)
    total_shares = fields.Integer(compute="_compute_totals", store=True)
    total_amount = fields.Monetary(compute="_compute_totals", store=True, string="Paid-up Value")
    currency_id = fields.Many2one(related="company_id.currency_id")
    transfer_count = fields.Integer(compute="_compute_transfer_count")

    _folio_unique = models.Constraint("UNIQUE(folio_no, company_id)", "This folio number is already used.")
    _partner_unique = models.Constraint("UNIQUE(partner_id, company_id)", "This partner is already a shareholder.")

    @api.depends("holding_ids.no_of_shares", "holding_ids.amount")
    def _compute_totals(self):
        for holder in self:
            holder.total_shares = sum(holder.holding_ids.mapped("no_of_shares"))
            holder.total_amount = sum(holder.holding_ids.mapped("amount"))

    def _compute_transfer_count(self):
        Transfer = self.env["calerp.share.transfer"]
        for holder in self:
            holder.transfer_count = Transfer.search_count(
                ["|", ("from_shareholder_id", "=", holder.id), ("to_shareholder_id", "=", holder.id)])

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("folio_no", "/") == "/":
                vals["folio_no"] = self.env["ir.sequence"].next_by_code("calerp.shareholder.folio") or "/"
        return super().create(vals_list)

    def action_view_ledger(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window", "name": _("Share Ledger"), "res_model": "calerp.share.transfer",
            "views": [[False, "list"], [False, "form"]],
            "domain": ["|", ("from_shareholder_id", "=", self.id), ("to_shareholder_id", "=", self.id)],
        }


class CalerpShareHolding(models.Model):
    _name = "calerp.share.holding"
    _description = "Share Holding"
    _order = "shareholder_id, share_type_id, from_no"

    shareholder_id = fields.Many2one("calerp.shareholder", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="shareholder_id.company_id", store=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    share_type_id = fields.Many2one("calerp.share.type", required=True)
    from_no = fields.Integer(required=True)
    to_no = fields.Integer(required=True)
    no_of_shares = fields.Integer(required=True)
    rate = fields.Monetary(help="Issue rate of these shares.")
    amount = fields.Monetary()


class CalerpShareTransfer(models.Model):
    _name = "calerp.share.transfer"
    _description = "Share Transfer"
    _inherit = ["mail.thread"]
    _order = "date desc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, copy=False, readonly=True, default="/")
    transfer_type = fields.Selection([("issue", "Issue"), ("purchase", "Buy-back"), ("transfer", "Transfer")],
                                     required=True, default="issue", tracking=True)
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    from_shareholder_id = fields.Many2one("calerp.shareholder", string="From Shareholder", check_company=True)
    to_shareholder_id = fields.Many2one("calerp.shareholder", string="To Shareholder", check_company=True)
    share_type_id = fields.Many2one("calerp.share.type", required=True)
    from_no = fields.Integer(string="From Share No.", required=True)
    to_no = fields.Integer(string="To Share No.", required=True)
    no_of_shares = fields.Integer(string="Number of Shares", required=True)
    rate = fields.Monetary(required=True)
    amount = fields.Monetary(compute="_compute_amount", store=True)
    equity_account_id = fields.Many2one("account.account", string="Equity / Liability Account", check_company=True)
    journal_id = fields.Many2one("account.journal", string="Paid Through", check_company=True,
                                 domain="[('type', 'in', ('bank', 'cash'))]",
                                 help="Bank or cash journal that received or paid the money.")
    move_id = fields.Many2one("account.move", string="Journal Entry", readonly=True, copy=False)
    state = fields.Selection([("draft", "Draft"), ("done", "Confirmed"), ("cancelled", "Cancelled")],
                             default="draft", required=True, tracking=True, copy=False)
    remarks = fields.Text()

    @api.depends("rate", "no_of_shares")
    def _compute_amount(self):
        for t in self:
            t.amount = t.currency_id.round(t.rate * t.no_of_shares) if t.currency_id else t.rate * t.no_of_shares

    @api.onchange("from_no", "no_of_shares")
    def _onchange_numbers(self):
        if self.from_no and self.no_of_shares:
            self.to_no = self.from_no + self.no_of_shares - 1

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("calerp.share.transfer") or "/"
        return super().create(vals_list)

    @api.constrains("transfer_type", "from_shareholder_id", "to_shareholder_id", "from_no", "to_no",
                    "no_of_shares", "equity_account_id", "journal_id")
    def _check_basic(self):
        for t in self:
            if t.from_no < 1 or t.to_no < t.from_no:
                raise ValidationError(_("Share numbers must start at 1 and the last number cannot be below the first."))
            if t.no_of_shares != t.to_no - t.from_no + 1:
                raise ValidationError(_("The number of shares does not match the share numbers."))
            if t.transfer_type == "issue" and not t.to_shareholder_id:
                raise ValidationError(_("Choose who receives the issued shares."))
            if t.transfer_type == "purchase" and not t.from_shareholder_id:
                raise ValidationError(_("Choose who sells the shares back."))
            if t.transfer_type == "transfer" and not (t.from_shareholder_id and t.to_shareholder_id):
                raise ValidationError(_("Choose both the seller and the buyer."))
            if t.from_shareholder_id and t.from_shareholder_id == t.to_shareholder_id:
                raise ValidationError(_("The seller and the buyer cannot be the same."))
            if t.transfer_type in ("issue", "purchase") and not (t.equity_account_id and t.journal_id):
                raise ValidationError(_("Issues and buy-backs need the equity account and the bank or cash journal."))

    # --------------------------------------------------------------- register
    @api.model
    def _replay(self, company, extra=None):
        """Replay confirmed transfers (plus ``extra``) in date order and return the register.

        Raises UserError at the first transfer that is not possible.
        """
        transfers = self.search([("company_id", "=", company.id), ("state", "=", "done")])
        if extra:
            transfers |= extra
        issued = {}   # share type id -> ranges
        holdings = {}  # (holder id, share type id) -> list of (from, to, rate)
        for t in transfers.sorted(lambda r: (r.date, r.id)):
            key_type = t.share_type_id.id
            a, b = t.from_no, t.to_no
            if t.transfer_type == "issue":
                if R.overlaps(issued.get(key_type, []), a, b):
                    raise UserError(_("%(t)s: shares %(a)s to %(b)s are already issued.", t=t.name, a=a, b=b))
                issued[key_type] = R.add(issued.get(key_type, []), a, b)
                holdings.setdefault((t.to_shareholder_id.id, key_type), []).append((a, b, t.rate))
                continue
            seller_key = (t.from_shareholder_id.id, key_type)
            held = holdings.get(seller_key, [])
            if not R.contains([(x, y) for x, y, _r in held], a, b):
                raise UserError(_("%(t)s: %(h)s does not hold shares %(a)s to %(b)s.",
                                  t=t.name, h=t.from_shareholder_id.name, a=a, b=b))
            moved = []
            remaining = []
            for x, y, rate in held:
                if y < a or x > b:
                    remaining.append((x, y, rate))
                    continue
                moved.append((max(x, a), min(y, b), rate))
                if x < a:
                    remaining.append((x, a - 1, rate))
                if y > b:
                    remaining.append((b + 1, y, rate))
            holdings[seller_key] = remaining
            if t.transfer_type == "purchase":
                issued[key_type] = R.subtract(issued.get(key_type, []), a, b)
            else:
                holdings.setdefault((t.to_shareholder_id.id, key_type), []).extend(moved)
        return holdings

    @api.model
    def _rebuild_holdings(self, company):
        holdings = self._replay(company)
        Holding = self.env["calerp.share.holding"].sudo()
        Holding.search([("company_id", "=", company.id)]).unlink()
        vals = []
        for (holder_id, type_id), parts in holdings.items():
            for x, y, rate in sorted(parts):
                n = y - x + 1
                vals.append({"shareholder_id": holder_id, "share_type_id": type_id, "from_no": x, "to_no": y,
                             "no_of_shares": n, "rate": rate, "amount": rate * n})
        Holding.create(vals)

    def _post_entry(self):
        self.ensure_one()
        if self.transfer_type == "transfer":
            return False
        cash_account = self.journal_id.default_account_id
        if not cash_account:
            raise UserError(_("The journal %s has no default account.", self.journal_id.name))
        partner = (self.to_shareholder_id or self.from_shareholder_id).partner_id
        if self.transfer_type == "issue":
            debit, credit = cash_account, self.equity_account_id
        else:
            debit, credit = self.equity_account_id, cash_account
        label = _("%(type)s of %(n)s %(st)s shares (%(a)s-%(b)s)", type=dict(
            self._fields["transfer_type"].selection)[self.transfer_type], n=self.no_of_shares,
            st=self.share_type_id.name, a=self.from_no, b=self.to_no)
        move = self.env["account.move"].create({
            "move_type": "entry", "journal_id": self.journal_id.id, "date": self.date, "ref": self.name,
            "company_id": self.company_id.id,
            "line_ids": [
                (0, 0, {"account_id": debit.id, "partner_id": partner.id, "name": label, "debit": self.amount, "credit": 0.0}),
                (0, 0, {"account_id": credit.id, "partner_id": partner.id, "name": label, "debit": 0.0, "credit": self.amount}),
            ],
        })
        move.action_post()
        return move

    def action_confirm(self):
        for t in self:
            if t.state != "draft":
                continue
            if float_compare(t.amount, 0.0, precision_digits=2) < 0:
                raise UserError(_("The amount cannot be negative."))
            t._replay(t.company_id, extra=t)  # raises if not possible
            move = t._post_entry()
            t.write({"state": "done", "move_id": move.id if move else False})
            t._rebuild_holdings(t.company_id)
        return True

    def action_cancel(self):
        for t in self:
            if t.state != "done":
                continue
            t.state = "cancelled"
            try:
                t._replay(t.company_id)
            except UserError as e:
                raise UserError(_("%(t)s cannot be cancelled because later transfers depend on it.\n%(e)s",
                                  t=t.name, e=e.args[0])) from None
            if t.move_id:
                t.move_id._reverse_moves([{"ref": _("Reversal of %s", t.name), "date": fields.Date.context_today(t)}],
                                         cancel=True)
            t._rebuild_holdings(t.company_id)
        return True

    def action_draft(self):
        self.filtered(lambda t: t.state == "cancelled").write({"state": "draft", "move_id": False})

    def unlink(self):
        if any(t.state == "done" for t in self):
            raise UserError(_("Cancel a confirmed transfer before deleting it."))
        return super().unlink()
