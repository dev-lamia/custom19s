{
    'name': 'Odoo AI Assistant', 'version': '19.0.1.0.0',
    'author': 'Softeko_Lamia', 'category': 'Customizations',
    'license': 'LGPL-3', 'depends': ['base', 'web'],
    'data': ['security/security.xml', 'security/ir.model.access.csv', 'views/policy.xml'],
    'assets': {'web.assets_backend': ['odoo_ai_assistant/static/src/chat.js', 'odoo_ai_assistant/static/src/chat.xml', 'odoo_ai_assistant/static/src/chat.scss']},
    'installable': True, 'application': True,
}
