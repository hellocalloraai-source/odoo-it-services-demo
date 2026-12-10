{
    "name": "CalERP Theme",
    "summary": "CalERP design system: typography, colours, login, branding, emails and report layout",
    "version": "19.0.1.0.0",
    "category": "CalERP/Platform",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["calerp_base", "web", "mail", "portal"],
    "data": [
        "data/ir_config_parameter.xml",
        "views/webclient_templates.xml",
        "views/mail_templates.xml",
        "views/report_templates.xml",
        "data/report_layout.xml",
    ],
    "assets": {
        "web._assets_primary_variables": [
            ("before", "web/static/src/scss/primary_variables.scss",
             "calerp_theme/static/src/scss/primary_variables.scss"),
        ],
        "web.assets_backend": [
            "calerp_theme/static/src/scss/fonts.scss",
            "calerp_theme/static/src/scss/backend.scss",
            "calerp_theme/static/src/js/branding.js",
        ],
        "web.assets_frontend": [
            "calerp_theme/static/src/scss/fonts.scss",
            "calerp_theme/static/src/scss/login.scss",
        ],
        "web.report_assets_common": [
            "calerp_theme/static/src/scss/fonts.scss",
            "calerp_theme/static/src/scss/report.scss",
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
    "auto_install": False,
}
