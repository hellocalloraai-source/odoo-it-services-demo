{
    "name": "CalERP Dashboard",
    "summary": "Role-based home dashboard with live KPIs for finance, sales, purchasing, inventory, manufacturing, projects and support",
    "version": "19.0.1.0.0",
    "category": "CalERP/Platform",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["calerp_base", "account", "sale_management", "purchase", "stock", "mrp", "project", "crm"],
    "data": [
        "views/dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "calerp_dashboard/static/src/dashboard/*",
        ],
    },
    "installable": True,
    "application": True,
}
