/** @odoo-module **/
// CalERP branding in the web client: browser tab titles, error dialog
// titles and the user menu (removes links to odoo.com).

import { registry } from "@web/core/registry";
import { session } from "@web/session";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import {
    ErrorDialog,
    ClientErrorDialog,
    NetworkErrorDialog,
    RPCErrorDialog,
} from "@web/core/errors/error_dialogs";

const BRAND = session.calerp_product_name || "CalERP";

// Browser title: "<page> · CalERP"
const titleService = registry.category("services").get("title");
registry.category("services").add(
    "title",
    {
        ...titleService,
        start(env, deps) {
            const service = titleService.start(env, deps);
            const original = service.setParts;
            const apply = () => {
                const current = document.title;
                if (!current || current === "Odoo") {
                    document.title = BRAND;
                } else if (!current.endsWith(` · ${BRAND}`)) {
                    document.title = `${current.replace(/ - Odoo$|^Odoo - /, "")} · ${BRAND}`;
                }
            };
            service.setParts = (parts) => {
                original(parts);
                apply();
            };
            service.setCounters = ((orig) => (counters) => {
                orig(counters);
                apply();
            })(service.setCounters);
            apply();
            return service;
        },
    },
    { force: true }
);

// Error dialogs: never show "Odoo ... Error" to end users
const rebrandTitle = {
    inferTitle() {
        super.inferTitle(...arguments);
        if (this.title) {
            this.title = this.title.toString().replace(/^Odoo /, `${BRAND} `);
        }
    },
};
patch(ErrorDialog.prototype, rebrandTitle);
patch(RPCErrorDialog.prototype, rebrandTitle);
ErrorDialog.title = _t("Something went wrong");
ClientErrorDialog.title = _t("Something went wrong");
NetworkErrorDialog.title = _t("Connection problem");

// User menu: remove items that point to odoo.com
const userMenu = registry.category("user_menuitems");
for (const key of ["support", "odoo_account"]) {
    if (userMenu.contains(key)) {
        userMenu.remove(key);
    }
}
