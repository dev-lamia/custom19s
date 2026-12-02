{
    'name': 'Chatter Log',
    'version': '19.0.11.0.0',
    'author': 'Softeko_Lamia',
    'category': 'Customizations',
    'summary': 'Record changes and Studio customizations in chatter',
    'description': 'Posts readable record changes in each record chatter, and every '
                   'Studio or technical customization in a per-model Customization Log.',
    'depends': ['base', 'mail', 'web'],
    'data': ['security/security.xml', 'security/ir.model.access.csv',
             'views/audit_views.xml', 'views/model_log_views.xml'],
    'assets': {'web.assets_backend': [
        'chatter_log/static/src/js/form_context.js',
        'chatter_log/static/src/js/customization_log_menu.js',
        'chatter_log/static/src/xml/customization_log_menu.xml',
    ]},
    'pre_init_hook': 'pre_init_hook',
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
