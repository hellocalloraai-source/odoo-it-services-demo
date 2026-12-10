/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

export class CalerpRevenueChart extends Component {
    static template = "calerp_dashboard.RevenueChart";
    static props = { chart: Object, onOpen: Function };

    setup() {
        this.state = useState({ hover: null });
        this.width = 560;
        this.height = 200;
        this.pad = { top: 16, right: 8, bottom: 28, left: 8 };
    }

    get bars() {
        const series = this.props.chart.series;
        const max = Math.max(...series.map((s) => s.value), 0) || 1;
        const innerW = this.width - this.pad.left - this.pad.right;
        const innerH = this.height - this.pad.top - this.pad.bottom;
        const slot = innerW / series.length;
        const barW = Math.min(36, slot * 0.5);
        return series.map((s, i) => {
            const h = Math.max(0, (s.value / max) * innerH);
            const x = this.pad.left + slot * i + (slot - barW) / 2;
            const y = this.pad.top + innerH - h;
            return {
                ...s,
                index: i,
                x,
                y,
                w: barW,
                h,
                cx: this.pad.left + slot * i + slot / 2,
                hitX: this.pad.left + slot * i,
                hitW: slot,
                path: this.roundedTop(x, y, barW, h, Math.min(4, h)),
            };
        });
    }

    get baseline() {
        return this.height - this.pad.bottom;
    }

    get isEmpty() {
        return this.props.chart.series.every((s) => !s.value);
    }

    roundedTop(x, y, w, h, r) {
        if (h <= 0) {
            return "";
        }
        return `M${x},${y + h} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h} Z`;
    }
}

export class CalerpDashboard extends Component {
    static template = "calerp_dashboard.Dashboard";
    static components = { CalerpRevenueChart };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ loading: true, error: null, data: null });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call("calerp.dashboard", "get_dashboard_data", []);
        } catch (e) {
            this.state.error = e?.data?.message || e?.message || _t("The dashboard could not be loaded.");
        } finally {
            this.state.loading = false;
        }
    }

    get greeting() {
        const h = new Date().getHours();
        if (h < 12) {
            return _t("Good morning");
        }
        if (h < 18) {
            return _t("Good afternoon");
        }
        return _t("Good evening");
    }

    get todayLabel() {
        return new Date().toLocaleDateString(undefined, {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric",
        });
    }

    openKpi(kpi) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: kpi.action.name,
            res_model: kpi.action.res_model,
            domain: kpi.action.domain,
            views: kpi.action.views,
            target: "current",
        });
    }

    openMonth(model, point) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: point.label,
            res_model: model,
            domain: point.domain,
            views: [[false, "list"], [false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("calerp_dashboard.home", CalerpDashboard);
