{
    'name': 'Global System Audit & Chatter Tracking',
    'version': '19.0.1.0.0',
    'author': 'Softeko_Lamia',
    'category': 'Customizations',
    'depends': ['base', 'mail'],
    'data': ['security/security.xml', 'security/ir.model.access.csv',
             'views/audit_views.xml'],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
