{
    "name": "Document Sequence Numbering",
    "version": "20.0.6.0.0",
    "summary": "Custom number sequences per customer, document type or condition for quotations, sales orders, invoices, purchase orders, transfers and manufacturing orders",
    "author": "Softeko",
    "maintainer": "Softeko",
    "website": "https://www.softeko.co/",
    "support": "contact@softeko.co",
    "category": "Customizations",
    "license": "LGPL-3",
    "depends": [
        "base",
        "web",
        "sale",
        "purchase",
        "stock",
        "mrp",
        "account",
    ],
    # Renamed from conditional_prefix_sequence and softeko_conditional_prefix_sequence:
    # two of them together would add every field and tab twice.
    "excludes": ["conditional_prefix_sequence", "softeko_conditional_prefix_sequence"],
    "data": [
        "security/security.xml",
        "security/ir.access.csv",
        "views/ir_sequence_views.xml",
    ],
    "images": ["static/description/images/cover_animation.gif"],
    "installable": True,
    "application": False,
}
