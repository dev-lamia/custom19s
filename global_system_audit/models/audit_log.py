from odoo import api, fields, models, _


class GlobalAuditLog(models.Model):
    _name = 'global.audit.log'
    _description = 'Global System Audit Event'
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
    ], string='Operation', required=True, index=True)
    details = fields.Text(string='Changes')
    category = fields.Selection([('technical', 'Technical'), ('business', 'Business')],
                                string='Category', index=True)
