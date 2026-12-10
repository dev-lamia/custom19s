from datetime import datetime, timezone
from zoneinfo import ZoneInfo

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



def audit_year_start_utc(now=None):
    """Return the Dhaka calendar-year boundary as a naive UTC datetime."""
    now = fields.Datetime.to_datetime(now if now is not None else fields.Datetime.now())
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    local = now.astimezone(ZoneInfo('Asia/Dhaka'))
    start = datetime(local.year, 1, 1, tzinfo=local.tzinfo)
    return start.astimezone(timezone.utc).replace(tzinfo=None)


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

    @api.model
    def _purge_previous_year_batch(self, limit=500):
        """Delete only dated central audit records before the current year."""
        if not audit_storage_ready(self.env):
            return 0, 0
        logs = self.sudo().with_context(
            _global_audit_internal=True, tracking_disable=True, active_test=False,
        )
        domain = [('event_date', '<', audit_year_start_utc())]
        expired = logs.search(domain, order='event_date, id', limit=limit)
        count = len(expired)
        if expired:
            expired.unlink()
        return count, logs.search_count(domain)

    @api.model
    def _cron_purge_previous_year(self):
        """Odoo scheduler commits and repeats batches while work remains."""
        processed, remaining = self._purge_previous_year_batch()
        self.env['ir.cron']._commit_progress(processed, remaining=remaining)
