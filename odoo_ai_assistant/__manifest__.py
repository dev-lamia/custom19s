{
    'name': 'Odoo AI Assistant', 'version': '19.0.3.0.0',
    'author': 'Softeko_Lamia', 'category': 'Customizations',
    'license': 'LGPL-3', 'depends': ['base', 'web'],
    'data': ['security/security.xml', 'security/ir.model.access.csv', 'views/policy.xml'],
    'assets': {'web.assets_backend': ['odoo_ai_assistant/static/src/chat.js', 'odoo_ai_assistant/static/src/chat.xml']},
    'installable': True, 'application': True,
}
