{
    "name": "CalERP Approvals",
    "summary": "Approval limits on sales orders, purchase orders, customer invoices and vendor bills "
               "by total, average discount, customer, product or product category",
    "version": "19.0.1.0.0",
    "category": "CalERP/Governance",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["calerp_base", "sale_management", "purchase", "account"],
    "data": [
        "security/ir.model.access.csv",
        "security/calerp_approvals_security.xml",
        "views/approval_rule_views.xml",
        "views/document_views.xml",
    ],
    "installable": True,
    "application": False,
}
