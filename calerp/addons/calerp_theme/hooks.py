CALERP_PRIMARY = "#1D4ED8"
CALERP_SECONDARY = "#0F172A"


def post_init_hook(env):
    """Apply the CalERP document layout and brand colours to every company."""
    layout = env.ref("calerp_theme.external_layout_calerp", raise_if_not_found=False)
    vals = {"primary_color": CALERP_PRIMARY, "secondary_color": CALERP_SECONDARY}
    if layout:
        vals["external_report_layout_id"] = layout.id
    env["res.company"].search([]).write(vals)
