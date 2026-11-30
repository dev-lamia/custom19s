{
    'name': 'Chatter Log',
    'version': '19.0.6.0.0',
    'author': 'Softeko_Lamia',
    'category': 'Customizations',
    'depends': ['base', 'mail', 'web'],
    'data': ['security/security.xml', 'security/ir.model.access.csv',
             'views/audit_views.xml'],
    'assets': {'web.assets_backend': [
        'global_system_audit/static/src/js/form_context.js',
    ]},
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
