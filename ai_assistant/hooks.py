import logging

from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

OLD_NAME = 'global_system_audit'
NEW_NAME = 'ai_assistant'


def pre_init_hook(env):
    """Take over a database that has the old `global_system_audit` addon.

    The old addon's external IDs (internal log model, fields, access rule and
    reader group) are moved to `ai_assistant` so its history and group members are
    kept, and the old module record is removed so both addons never run together.
    """
    if env["ir.module.module"].sudo().search_count([
        ("name", "=", "chatter_log"),
        ("state", "in", ["installed", "to upgrade", "to remove", "to install"]),
    ]):
        raise UserError("Existing chatter_log detected. Follow the module rename migration in README.md; do not uninstall it.")
    cr = env.cr
    cr.execute("SELECT id, state FROM ir_module_module WHERE name = %s", [OLD_NAME])
    row = cr.fetchone()
    if not row:
        return
    if row[1] not in ('installed', 'to upgrade', 'to remove'):
        return
    _logger.info('Chatter Log: taking over data from %s', OLD_NAME)
    # Never overwrite an ID that ai_assistant already owns.
    cr.execute("""
        DELETE FROM ir_model_data old
         USING ir_model_data new
         WHERE old.module = %s AND new.module = %s AND old.name = new.name
    """, [OLD_NAME, NEW_NAME])
    cr.execute("UPDATE ir_model_data SET module = %s WHERE module = %s", [NEW_NAME, OLD_NAME])
    cr.execute("""
        DELETE FROM ir_model_data
         WHERE module = 'base' AND model = 'ir.module.module' AND name = %s
    """, ['module_' + OLD_NAME])
    cr.execute("DELETE FROM ir_module_module WHERE id = %s", [row[0]])
