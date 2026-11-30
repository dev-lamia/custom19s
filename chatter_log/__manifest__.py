{
    'name': 'Chatter Log',
    'version': '19.0.8.0.0',
    'author': 'Softeko_Lamia',
    'category': 'Customizations',
    'depends': ['base', 'mail', 'web'],
    'data': ['security/security.xml', 'security/ir.model.access.csv',
             'views/audit_views.xml'],
    'assets': {'web.assets_backend': [
        'chatter_log/static/src/js/form_context.js',
    ]},
    'pre_init_hook': 'pre_init_hook',
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
