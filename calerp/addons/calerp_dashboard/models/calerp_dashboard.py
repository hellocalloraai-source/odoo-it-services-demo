"""Server side of the CalERP home dashboard.

Every KPI is computed with the ORM as the current user, so record rules and
multi-company restrictions apply. A section is only returned when the user
belongs to the group that owns it.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.tools.misc import format_amount


class CalerpDashboard(models.AbstractModel):
    _name = "calerp.dashboard"
    _description = "CalERP Dashboard"

    # ------------------------------------------------------------------ helpers
    def _kpi(self, key, label, value, model, domain, fmt="number", hint=None, tone=None, views=None):
        return {
            "key": key,
            "label": label,
            "value": value,
            "display": self._fmt(value, fmt),
            "hint": hint,
            "tone": tone,
            "action": {
                "name": label,
                "res_model": model,
                "domain": domain,
                "views": views or [[False, "list"], [False, "form"]],
            },
        }

    def _fmt(self, value, fmt):
        if fmt == "money":
            return format_amount(self.env, value or 0.0, self.env.company.currency_id)
        if fmt == "hours":
            return _("%(h)s h", h=f"{value or 0:,.1f}")
        return f"{int(value or 0):,}"

    def _sum(self, model, domain, field):
        groups = self.env[model]._read_group(domain, aggregates=[f"{field}:sum"])
        return groups[0][0] if groups and groups[0][0] else 0.0

    def _has(self, xmlid):
        return self.env.user.has_group(xmlid)

    # --------------------------------------------------------------- sections
    def _section_finance(self, today, month_start):
        company_ids = self.env.companies.ids
        base_out = [("move_type", "in", ("out_invoice", "out_refund")), ("state", "=", "posted"),
                    ("company_id", "in", company_ids)]
        base_in = [("move_type", "in", ("in_invoice", "in_refund")), ("state", "=", "posted"),
                   ("company_id", "in", company_ids)]
        open_ar = base_out + [("payment_state", "in", ("not_paid", "partial"))]
        overdue_ar = open_ar + [("invoice_date_due", "<", today)]
        open_ap = base_in + [("payment_state", "in", ("not_paid", "partial"))]
        overdue_ap = open_ap + [("invoice_date_due", "<", today)]
        month_rev = base_out + [("invoice_date", ">=", month_start), ("invoice_date", "<=", today)]
        overdue_value = self._sum("account.move", overdue_ar, "amount_residual_signed")
        kpis = [
            self._kpi("revenue_mtd", _("Revenue this month"),
                      self._sum("account.move", month_rev, "amount_untaxed_signed"),
                      "account.move", month_rev, "money", _("Posted invoices, before tax")),
            self._kpi("ar_open", _("Receivables"),
                      self._sum("account.move", open_ar, "amount_residual_signed"),
                      "account.move", open_ar, "money", _("Unpaid customer invoices")),
            self._kpi("ar_overdue", _("Overdue receivables"), overdue_value,
                      "account.move", overdue_ar, "money", _("Past due date"),
                      "danger" if overdue_value else None),
            self._kpi("ap_open", _("Payables"),
                      -self._sum("account.move", open_ap, "amount_residual_signed"),
                      "account.move", open_ap, "money", _("Unpaid vendor bills")),
            self._kpi("ap_overdue", _("Overdue payables"),
                      -self._sum("account.move", overdue_ap, "amount_residual_signed"),
                      "account.move", overdue_ap, "money", _("Past due date")),
        ]
        # Monthly revenue, last 6 months including the current one
        start = month_start - relativedelta(months=5)
        rows = self.env["account.move"]._read_group(
            base_out + [("invoice_date", ">=", start), ("invoice_date", "<=", today)],
            groupby=["invoice_date:month"], aggregates=["amount_untaxed_signed:sum"],
        )
        by_month = {d.strftime("%Y-%m"): v for d, v in rows if d}
        series = []
        for i in range(6):
            m = start + relativedelta(months=i)
            key = m.strftime("%Y-%m")
            value = by_month.get(key, 0.0) or 0.0
            series.append({
                "key": key,
                "label": m.strftime("%b"),
                "value": value,
                "display": self._fmt(value, "money"),
                "domain": base_out + [("invoice_date", ">=", m),
                                      ("invoice_date", "<", m + relativedelta(months=1))],
            })
        return {
            "key": "finance",
            "title": _("Finance"),
            "kpis": kpis,
            "chart": {"title": _("Revenue by month, before tax"), "model": "account.move", "series": series},
        }

    def _section_sales(self, today, month_start):
        quotes = [("state", "in", ("draft", "sent"))]
        orders_mtd = [("state", "=", "sale"), ("date_order", ">=", fields.Datetime.to_datetime(month_start))]
        to_invoice = [("invoice_status", "=", "to invoice")]
        expired = quotes + [("validity_date", "<", today)]
        return {
            "key": "sales",
            "title": _("Sales"),
            "kpis": [
                self._kpi("quotes_open", _("Open quotations"), self.env["sale.order"].search_count(quotes),
                          "sale.order", quotes, hint=_("Draft or sent")),
                self._kpi("quotes_value", _("Quotation value"),
                          self._sum("sale.order", quotes, "amount_untaxed"), "sale.order", quotes, "money"),
                self._kpi("orders_mtd", _("Orders this month"),
                          self._sum("sale.order", orders_mtd, "amount_untaxed"), "sale.order", orders_mtd,
                          "money", _("Confirmed, before tax")),
                self._kpi("to_invoice", _("Orders to invoice"), self.env["sale.order"].search_count(to_invoice),
                          "sale.order", to_invoice),
                self._kpi("quotes_expired", _("Expired quotations"),
                          self.env["sale.order"].search_count(expired), "sale.order", expired,
                          tone="warning" if self.env["sale.order"].search_count(expired) else None),
            ],
        }

    def _section_crm(self, today, month_start):
        pipeline = [("type", "=", "opportunity"), ("active", "=", True), ("probability", "<", 100)]
        won = [("type", "=", "opportunity"), ("probability", "=", 100),
               ("date_closed", ">=", fields.Datetime.to_datetime(month_start))]
        new_leads = [("create_date", ">=", fields.Datetime.to_datetime(month_start))]
        return {
            "key": "crm",
            "title": _("Pipeline"),
            "kpis": [
                self._kpi("pipeline_value", _("Open pipeline"),
                          self._sum("crm.lead", pipeline, "expected_revenue"), "crm.lead", pipeline, "money",
                          views=[[False, "kanban"], [False, "list"], [False, "form"]]),
                self._kpi("opps_open", _("Open opportunities"), self.env["crm.lead"].search_count(pipeline),
                          "crm.lead", pipeline, views=[[False, "kanban"], [False, "list"], [False, "form"]]),
                self._kpi("won_mtd", _("Won this month"), self._sum("crm.lead", won, "expected_revenue"),
                          "crm.lead", won, "money"),
                self._kpi("leads_mtd", _("New leads this month"), self.env["crm.lead"].search_count(new_leads),
                          "crm.lead", new_leads),
            ],
        }

    def _section_purchase(self, today, month_start):
        rfqs = [("state", "in", ("draft", "sent", "to approve"))]
        to_receive = [("state", "=", "purchase"), ("receipt_status", "in", ("pending", "partial"))]
        to_bill = [("invoice_status", "=", "to invoice")]
        late = to_receive + [("date_planned", "<", fields.Datetime.to_datetime(today))]
        late_count = self.env["purchase.order"].search_count(late)
        return {
            "key": "purchase",
            "title": _("Purchasing"),
            "kpis": [
                self._kpi("rfqs", _("Open RFQs"), self.env["purchase.order"].search_count(rfqs),
                          "purchase.order", rfqs),
                self._kpi("po_to_receive", _("Orders to receive"),
                          self.env["purchase.order"].search_count(to_receive), "purchase.order", to_receive),
                self._kpi("po_late", _("Late deliveries from vendors"), late_count, "purchase.order", late,
                          tone="warning" if late_count else None),
                self._kpi("po_to_bill", _("Orders waiting for bills"),
                          self.env["purchase.order"].search_count(to_bill), "purchase.order", to_bill),
            ],
        }

    def _section_inventory(self, today, month_start):
        ready_in = [("picking_type_code", "=", "incoming"), ("state", "=", "assigned")]
        ready_out = [("picking_type_code", "=", "outgoing"), ("state", "=", "assigned")]
        late = [("state", "in", ("assigned", "waiting", "confirmed")),
                ("scheduled_date", "<", fields.Datetime.now())]
        waiting = [("state", "in", ("waiting", "confirmed"))]
        reorder = [("qty_to_order", ">", 0)]
        late_count = self.env["stock.picking"].search_count(late)
        return {
            "key": "inventory",
            "title": _("Inventory"),
            "kpis": [
                self._kpi("receipts_ready", _("Receipts ready"), self.env["stock.picking"].search_count(ready_in),
                          "stock.picking", ready_in),
                self._kpi("deliveries_ready", _("Deliveries ready"),
                          self.env["stock.picking"].search_count(ready_out), "stock.picking", ready_out),
                self._kpi("transfers_late", _("Late transfers"), late_count, "stock.picking", late,
                          tone="danger" if late_count else None),
                self._kpi("transfers_waiting", _("Waiting for stock"),
                          self.env["stock.picking"].search_count(waiting), "stock.picking", waiting),
                self._kpi("reorder", _("Items to reorder"),
                          self.env["stock.warehouse.orderpoint"].search_count(reorder),
                          "stock.warehouse.orderpoint", reorder, hint=_("Below minimum stock")),
            ],
        }

    def _section_manufacturing(self, today, month_start):
        in_progress = [("state", "in", ("confirmed", "progress", "to_close"))]
        late = in_progress + [("date_start", "<", fields.Datetime.now())]
        done_mtd = [("state", "=", "done"), ("date_finished", ">=", fields.Datetime.to_datetime(month_start))]
        late_count = self.env["mrp.production"].search_count(late)
        return {
            "key": "manufacturing",
            "title": _("Manufacturing"),
            "kpis": [
                self._kpi("mo_open", _("Open manufacturing orders"),
                          self.env["mrp.production"].search_count(in_progress), "mrp.production", in_progress),
                self._kpi("mo_late", _("Late to start"), late_count, "mrp.production", late,
                          tone="warning" if late_count else None),
                self._kpi("mo_done_mtd", _("Completed this month"),
                          self.env["mrp.production"].search_count(done_mtd), "mrp.production", done_mtd),
            ],
        }

    def _section_projects(self, today, month_start):
        open_tasks = [("is_closed", "=", False), ("project_id", "!=", False)]
        overdue = open_tasks + [("date_deadline", "<", fields.Datetime.to_datetime(today))]
        mine = open_tasks + [("user_ids", "in", self.env.uid)]
        kpis = [
            self._kpi("tasks_open", _("Open tasks"), self.env["project.task"].search_count(open_tasks),
                      "project.task", open_tasks),
            self._kpi("tasks_overdue", _("Overdue tasks"), self.env["project.task"].search_count(overdue),
                      "project.task", overdue,
                      tone="danger" if self.env["project.task"].search_count(overdue) else None),
            self._kpi("tasks_mine", _("My open tasks"), self.env["project.task"].search_count(mine),
                      "project.task", mine),
        ]
        if "account.analytic.line" in self.env and "project_id" in self.env["account.analytic.line"]._fields:
            hours = [("project_id", "!=", False), ("date", ">=", month_start)]
            kpis.append(self._kpi("hours_mtd", _("Hours logged this month"),
                                  self._sum("account.analytic.line", hours, "unit_amount"),
                                  "account.analytic.line", hours, "hours"))
        return {"key": "projects", "title": _("Projects"), "kpis": kpis}

    def _section_support(self, today, month_start):
        Ticket = self.env["helpdesk.ticket"]
        open_t = [("closed", "=", False)] if "closed" in Ticket._fields else [("stage_id.closed", "=", False)]
        unassigned = open_t + [("user_id", "=", False)]
        kpis = [
            self._kpi("tickets_open", _("Open tickets"), Ticket.search_count(open_t), "helpdesk.ticket", open_t),
            self._kpi("tickets_unassigned", _("Unassigned tickets"), Ticket.search_count(unassigned),
                      "helpdesk.ticket", unassigned,
                      tone="warning" if Ticket.search_count(unassigned) else None),
        ]
        if "sla_expired" in Ticket._fields:
            breached = open_t + [("sla_expired", "=", True)]
            kpis.append(self._kpi("tickets_sla", _("SLA breached"), Ticket.search_count(breached),
                                  "helpdesk.ticket", breached,
                                  tone="danger" if Ticket.search_count(breached) else None))
        return {"key": "support", "title": _("Support"), "kpis": kpis}

    # ------------------------------------------------------------------ API
    @api.model
    def get_dashboard_data(self):
        today = fields.Date.context_today(self)
        month_start = today.replace(day=1)
        sections = []
        plan = [
            ("account.group_account_invoice", "account.move", self._section_finance),
            ("sales_team.group_sale_salesman", "sale.order", self._section_sales),
            ("sales_team.group_sale_salesman", "crm.lead", self._section_crm),
            ("purchase.group_purchase_user", "purchase.order", self._section_purchase),
            ("stock.group_stock_user", "stock.picking", self._section_inventory),
            ("mrp.group_mrp_user", "mrp.production", self._section_manufacturing),
            ("project.group_project_user", "project.task", self._section_projects),
            (None, "helpdesk.ticket", self._section_support),
        ]
        for group, model, builder in plan:
            if model not in self.env:
                continue
            if group and not self._has(group):
                continue
            if not self.env["ir.model.access"].check(model, "read", raise_exception=False):
                continue
            sections.append(builder(today, month_start))
        user = self.env.user
        return {
            "user_name": user.name,
            "company_name": self.env.company.name,
            "product_name": self.env.company.calerp_product_name or "CalERP",
            "today": fields.Date.to_string(today),
            "sections": sections,
        }
