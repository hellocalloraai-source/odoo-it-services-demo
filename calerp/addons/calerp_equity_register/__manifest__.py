{
    "name": "CalERP Equity Register",
    "summary": "Shareholders, share types and share issues, buy-backs and transfers with folio numbers, "
               "distinctive share numbers, journal entries and a live register of holdings",
    "version": "19.0.1.0.0",
    "category": "CalERP/Accounting",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["calerp_base", "account"],
    "data": [
        "security/ir.model.access.csv",
        "security/equity_security.xml",
        "data/ir_sequence.xml",
        "views/equity_views.xml",
    ],
    "installable": True,
    "application": False,
}
