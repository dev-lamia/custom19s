from odoo import api, fields, models, _
from odoo.tools.sql import table_columns


def audit_storage_ready(env):
    """Check physical storage, not just the loaded Python registry.

    The web upgrade path can write records before the ORM adds new columns.
    Do not cache this result: schema changes can occur during an upgrade.
    """
    if (env.context.get('install_mode') or not env.registry.ready
            or 'global.audit.log' not in env.registry.models):
        return False
    log = env['global.audit.log']
    required = {name for name, field in log._fields.items()
                if field.store and field.column_type}
    return required.issubset(table_columns(env.cr, log._table))



class GlobalAuditLog(models.Model):
    _name = 'global.audit.log'
    _description = 'Chatter Log Event'
    _order = 'id desc'
    _rec_name = 'record_name'
    _inherit = ['mail.thread']

    model_name = fields.Char(string='Model', required=True, index=True)
    record_id = fields.Integer(string='Record ID', index=True)
    record_name = fields.Char(string='Record Name')
    actor_id = fields.Many2one('res.users', string='User', ondelete='set null', index=True)
    actor_name = fields.Char(string='User Name', required=True)
    event_date = fields.Datetime(string='Event Time', default=fields.Datetime.now, index=True)
    operation = fields.Selection([
        ('create', 'Create'), ('write', 'Update'), ('unlink', 'Delete'),
        ('archive', 'Archive'), ('unarchive', 'Unarchive'),
        ('login', 'Login'), ('logout', 'Logout'), ('login_failed', 'Failed Login'),
        ('view', 'Open View'), ('read', 'Read'), ('search', 'Search / Filter / Group By'),
        ('action', 'Action'), ('export', 'Export'), ('import', 'Import'),
        ('report', 'Report'), ('download', 'Download'),
    ], string='Operation', required=True, index=True)
    details = fields.Text(string='Changes')
    category = fields.Selection([('technical', 'Technical'), ('business', 'Business')],
                                string='Category', index=True)

    company_id = fields.Many2one('res.company', string='Company', index=True)
    affected_model = fields.Char(string='Affected Model', index=True)
    source = fields.Char(string='Source', index=True)
    route = fields.Char(string='Request Route')
    view_type = fields.Char(string='View Type', index=True)
    view_name = fields.Char(string='View / Template Name')
    xml_id = fields.Char(string='XML ID', index=True)
    report_name = fields.Char(string='Report Name', index=True)
    action_name = fields.Char(string='Action / Method', index=True)
    action_id = fields.Integer(string='Action ID')
    ip_address = fields.Char(string='IP Address', index=True)
    user_agent = fields.Char(string='Browser / OS')
    outcome = fields.Selection([('success', 'Success'), ('failed', 'Failed'),
                                ('observed', 'Client Observed')], default='success', index=True)
    summary_html = fields.Html(string='Change Summary', sanitize=True, sanitize_style=False)
    code_diff_html = fields.Html(string='Code Diff', sanitize=True, sanitize_style=False)
    previous_code = fields.Text(string='Previous Code')
    new_code = fields.Text(string='New Code')
    search_structure = fields.Text(string='Search / Group Structure')
