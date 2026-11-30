from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for xmlid in ('menu_audit_all', 'menu_audit_root'):
        menu = env.ref('global_system_audit.' + xmlid, raise_if_not_found=False)
        if menu and menu.exists():
            menu.with_context(_global_audit_internal=True).unlink()
