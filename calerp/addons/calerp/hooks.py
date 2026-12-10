"""Post-install setup for CalERP: India defaults and the home screen."""

import logging

_logger = logging.getLogger(__name__)

INDIA_TZ = "Asia/Kolkata"


def setup_india_company(env, company):
    """Configure ``company`` for India when it is safe to do so.

    The chart of accounts is only switched when the company has no journal
    entries yet, so running this on a live company never alters its books.
    Returns True when the Indian chart was loaded.
    """
    india = env.ref("base.in")
    inr = env.ref("base.INR")
    if not inr.active:
        inr.active = True

    has_entries = bool(env["account.move"].sudo().search_count([("company_id", "=", company.id)], limit=1))
    if company.chart_template == "in":
        _logger.info("CalERP: %s already uses the Indian chart of accounts", company.name)
        loaded = False
    elif has_entries:
        _logger.warning(
            "CalERP: %s already has journal entries; leaving its chart of accounts (%s) unchanged",
            company.name, company.chart_template,
        )
        loaded = False
    else:
        company.partner_id.country_id = india
        env["account.chart.template"].try_loading("in", company, install_demo=False)
        loaded = True
        _logger.info("CalERP: loaded the Indian chart of accounts on %s", company.name)

    if not company.country_id:
        company.partner_id.country_id = india
    if company.partner_id.tz != INDIA_TZ and company.country_id == india:
        company.partner_id.tz = INDIA_TZ
    return loaded


def _setup_main_company(env):
    setup_india_company(env, env.ref("base.main_company"))


def post_init_hook(env):
    company = env.ref("base.main_company")
    if not env.registry.loaded:
        # When accounting is installed in the same run, the account module
        # defers loading a chart of accounts until the registry is ready
        # (ir.module.module._register_hook) and would pick the generic chart
        # because the company has no country yet. Take that slot so the
        # Indian chart is loaded instead, once, at the right moment.
        env.registry._auto_install_template = _setup_main_company
    else:
        setup_india_company(env, company)

    # Users without a home action land on the CalERP dashboard.
    dashboard = env.ref("calerp_dashboard.action_calerp_dashboard")
    users = env["res.users"].with_context(active_test=False).search([("share", "=", False), ("action_id", "=", False)])
    users.write({"action_id": dashboard.id})
    # ...and so do users created later.
    env["ir.default"].set("res.users", "action_id", dashboard.id)
    users.filtered(lambda u: not u.tz).write({"tz": INDIA_TZ})
