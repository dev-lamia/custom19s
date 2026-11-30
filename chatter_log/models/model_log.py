from odoo import _, api, fields, models


class ChatterLogModel(models.Model):
    """One record per model; its chatter holds every customization of that model.

    Customizations are Studio and Settings > Technical changes (views, fields,
    menus, actions, reports, access rights, record rules, automations). They are
    posted here whether they were made from a form, a list or anywhere else.
    Changes that belong to no model (for example an app root menu) go to the
    single "General" log, which has no model.
    """
    _name = 'chatter.log.model'
    _description = 'Customization Log'
    _inherit = ['mail.thread']
    _order = 'name, id'

    name = fields.Char(required=True, readonly=True)
    model_id = fields.Many2one('ir.model', string='Model', ondelete='cascade',
                               readonly=True, index=True)
    model = fields.Char(related='model_id.model', string='Technical Name', store=True)

    _model_unique = models.Constraint('UNIQUE(model_id)', 'One customization log per model.')

    @api.model
    def _get_for_model(self, model_name):
        """Log record for a model name ('' = General), created on first use."""
        logs = self.sudo().with_context(active_test=False, _global_audit_internal=True,
                                        mail_create_nolog=True, mail_create_nosubscribe=True,
                                        tracking_disable=True)
        if model_name:
            ir_model = self.env['ir.model'].sudo()._get(model_name)
            if not ir_model:
                return logs.browse()
            log = logs.search([('model_id', '=', ir_model.id)], limit=1)
            if not log:
                with self.env.cr.savepoint():
                    log = logs.create({'name': ir_model.name, 'model_id': ir_model.id})
            return log
        log = logs.search([('model_id', '=', False)], limit=1)
        if not log:
            log = logs.create({'name': _('General')})
        return log

    @api.model
    def action_open_for_model(self, model_name):
        """Open a model's customization log (used by the form/list gear menu)."""
        if not self.env.user.has_group('base.group_system'):
            return False
        log = self._get_for_model(model_name or '')
        if not log:
            return False
        return {
            'type': 'ir.actions.act_window',
            'name': _('Customization Log'),
            'res_model': self._name,
            'res_id': log.id,
            'views': [(False, 'form')],
            'target': 'current',
        }
