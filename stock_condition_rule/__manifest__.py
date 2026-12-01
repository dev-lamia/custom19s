{
    'name': 'Stock Condition Rules',
    'version': '19.0.1.0.0',
    'summary': 'Control which location stock goes to (From → To) based on its condition, '
               'with quarantine decisions and approval',
    'description': """
Stock Condition Rules
=====================
* Configurable stock conditions (Released, Return to Vendor, Rejected, ...)
* From → To location rules per condition, optionally per product category / product
* Condition-controlled locations (e.g. Quarantine): nothing leaves them without a condition rule
* Optional approval per rule (e.g. Reject needs Top Management)
* Quarantine decision wizard: select stock, pick a condition, the transfer is created for you
""",
    'category': 'Inventory/Inventory',
    'author': 'Softeko',
    'license': 'LGPL-3',
    'depends': ['stock', 'mail'],
    'data': [
        'security/stock_condition_security.xml',
        'security/ir.model.access.csv',
        'data/stock_condition_data.xml',
        'views/stock_condition_views.xml',
        'views/stock_condition_rule_views.xml',
        'views/stock_location_views.xml',
        'views/stock_picking_views.xml',
        'wizard/stock_condition_decision_views.xml',
        'views/stock_quant_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': False,
}
