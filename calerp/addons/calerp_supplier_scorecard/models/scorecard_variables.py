"""Built-in scorecard variables, computed from Odoo purchase and stock data.

Each method returns a number for one supplier and one period. Variables are
matched to the records in data/scorecard_variable_data.xml by code.
"""
from datetime import datetime, time, timedelta

from odoo import api, fields, models


class CalerpScorecardVariableEngine(models.AbstractModel):
    _name = "calerp.scorecard.variable.engine"
    _description = "Supplier Scorecard Variable Engine"

    @api.model
    def _compute_all(self, partner, date_start, date_end):
        ctx = self._context_data(partner.commercial_partner_id, date_start, date_end)
        variables = self.env["calerp.scorecard.variable"].search([])
        result = {}
        for var in variables:
            result[var.code] = (var.name, float(ctx["values"].get(var.code, 0.0)))
        return result

    @api.model
    def _context_data(self, vendor, date_start, date_end):
        start_dt = datetime.combine(date_start, time.min)
        end_dt = datetime.combine(date_end, time.max)
        vendor_ids = self.env["res.partner"].with_context(active_test=False).search(
            [("id", "child_of", vendor.id)]).ids

        # --- order lines scheduled in the period (delivery performance)
        lines = self.env["purchase.order.line"].sudo().search([
            ("order_id.partner_id", "in", vendor_ids),
            ("order_id.state", "in", ("purchase", "done")),
            ("display_type", "=", False),
            ("date_planned", ">=", start_dt), ("date_planned", "<=", end_dt),
        ])
        total_shipments = on_time = 0
        cost_on_time = cost_delayed = 0.0
        days_late = 0
        today = fields.Date.context_today(self)
        for line in lines:
            planned = line.date_planned.date()
            done_moves = line.move_ids.filtered(
                lambda m: m.state == "done" and m.picking_code == "incoming" and not m.origin_returned_move_id)
            received = sum(done_moves.mapped("quantity"))
            full = line.product_qty <= 0 or received + 1e-6 >= line.product_qty
            on_time_moves = done_moves.filtered(lambda m: m.date.date() <= planned)
            received_on_time = sum(on_time_moves.mapped("quantity"))
            total_shipments += 1
            if line.product_qty <= 0 or received_on_time + 1e-6 >= line.product_qty:
                on_time += 1
                cost_on_time += line.price_subtotal
            else:
                cost_delayed += line.price_subtotal
                if full and done_moves:
                    last = max(done_moves.mapped("date")).date()
                    days_late += max(0, (last - planned).days)
                else:
                    days_late += max(0, (min(today, date_end) - planned).days)

        # --- goods received and returned in the period (quality)
        Move = self.env["stock.move"].sudo()
        received_moves = Move.search([
            ("state", "=", "done"), ("picking_code", "=", "incoming"),
            ("origin_returned_move_id", "=", False),
            ("picking_id.partner_id", "in", vendor_ids),
            ("date", ">=", start_dt), ("date", "<=", end_dt),
        ])
        returned_moves = Move.search([
            ("state", "=", "done"), ("origin_returned_move_id", "!=", False),
            ("location_dest_id.usage", "=", "supplier"),
            ("picking_id.partner_id", "in", vendor_ids),
            ("date", ">=", start_dt), ("date", "<=", end_dt),
        ])

        def amount(moves):
            return sum(m.quantity * (m.purchase_line_id.price_unit if m.purchase_line_id else m.price_unit)
                       for m in moves)

        received_qty = sum(received_moves.mapped("quantity"))
        rejected_qty = sum(returned_moves.mapped("quantity"))
        received_amt = amount(received_moves)
        rejected_amt = amount(returned_moves)

        # --- RFQs and orders created in the period (responsiveness and volume)
        orders = self.env["purchase.order"].sudo().search([
            ("partner_id", "in", vendor_ids),
            ("create_date", ">=", start_dt), ("create_date", "<=", end_dt),
        ])

        values = {
            "total_ordered": sum(lines.mapped("product_qty")),
            "total_invoiced": sum(lines.mapped("qty_invoiced")),
            "total_shipments": total_shipments,
            "on_time_shipment_num": on_time,
            "late_shipments": total_shipments - on_time,
            "cost_of_on_time_shipments": cost_on_time,
            "cost_of_delayed_shipments": cost_delayed,
            "tot_cost_shipments": cost_on_time + cost_delayed,
            "tot_days_late": days_late,
            "total_received_items": received_qty,
            "total_received_amount": received_amt,
            "total_rejected_items": rejected_qty,
            "total_rejected_amount": rejected_amt,
            "total_accepted_items": max(0.0, received_qty - rejected_qty),
            "total_accepted_amount": max(0.0, received_amt - rejected_amt),
            "rfq_total_number": len(orders),
            "rfq_total_items": len(orders.order_line.filtered(lambda l: not l.display_type)),
            "total_working_days": (date_end - date_start + timedelta(days=1)).days,
        }
        return {"values": values}
