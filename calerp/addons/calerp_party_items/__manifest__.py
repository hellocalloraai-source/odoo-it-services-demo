{
    "name": "CalERP Party-Specific Items",
    "summary": "Restrict which products can be sold to a customer or bought from a supplier",
    "description": """
Party-specific items
====================
Define, per customer or supplier, the products (or product categories) that
may be used with that party. When at least one rule exists for a party, the
product pickers on quotations, sales orders, RFQs and purchase orders only
offer matching products, and saving a line with any other product is refused.
Parties with no rules are unrestricted.
""",
    "version": "19.0.1.0.0",
    "category": "CalERP/Sales",
    "author": "Callora",
    "website": "https://callora.co.in",
    "license": "LGPL-3",
    "depends": ["calerp_base", "sale_management", "purchase"],
    "data": [
        "security/ir.model.access.csv",
        "views/party_item_views.xml",
    ],
    "installable": True,
}
