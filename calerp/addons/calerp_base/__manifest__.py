{
    "name": "CalERP Base",
    "summary": "CalERP by Callora: platform roles, settings and shared building blocks",
    "version": "19.0.1.0.0",
    "category": "CalERP/Platform",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["mail", "account", "sale_management", "purchase", "stock"],
    "data": [
        "security/calerp_security.xml",
        "security/ir.model.access.csv",
        "views/calerp_menus.xml",
        "views/res_config_settings_views.xml",
    ],
    "installable": True,
    "application": False,
}
