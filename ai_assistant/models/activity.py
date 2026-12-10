import json
import logging
import re

from odoo import api, models
from odoo.http import request

from .audit_log import audit_storage_ready

_logger = logging.getLogger(__name__)


class AuditActivity(models.Model):
    _inherit = 'global.audit.log'

    @api.model
    def _record_activity(self, operation, **values):
        actor = self.env.user
        if not actor or not audit_storage_ready(self.env):
            return
        try:
            with self.env.cr.savepoint():
                http = request.httprequest if request else None
                self.sudo().with_context(_global_audit_internal=True).create({
                    'model_name': 'res.users', 'record_name': actor.name,
                    'actor_id': actor.id, 'actor_name': actor.name,
                    'company_id': actor.company_id.id, 'operation': operation,
                    'source': 'Server', 'ip_address': http.remote_addr if http else False,
                    'user_agent': str(http.user_agent)[:512] if http else False,
                    **values,
                })
        except Exception:
            _logger.warning('Activity logging failed', exc_info=True)

    @api.model
    def record_web_activity(self, events):
        """Untrusted client telemetry, never authoritative audit evidence."""
        if not self.env.user.has_group('base.group_user') or not isinstance(events, list):
            return False
        for event in events[:30]:
            if not isinstance(event, dict):
                continue
            operation = event.get('operation')
            model = event.get('model') or 'web.client'
            if (operation not in {'view', 'read', 'search', 'action', 'export', 'import', 'report', 'download'}
                    or not isinstance(model, str) or not re.fullmatch(r'[\w.]{1,128}', model)
                    or model.startswith(('global.audit.', 'chatter.log.', 'auth.', 'res.users.apikeys'))):
                continue
            if model != 'web.client' and model not in self.env.registry.models:
                continue
            method = event.get('method') or ''
            method = method if isinstance(method, str) and re.fullmatch(r'[\w.]{1,128}', method) else ''
            view = event.get('view')
            view = view if view in ('form', 'list', 'kanban', 'calendar', 'pivot', 'graph', 'activity') else ''
            structure = event.get('structure')
            # Only field/operator metadata; never arbitrary search operands.
            safe = []
            if isinstance(structure, list):
                for item in structure[:40]:
                    if isinstance(item, str) and re.fullmatch(r'[\w.: !<>=]{1,100}', item):
                        safe.append(item)
            self._record_activity(operation, model_name=model, record_name=model,
                                  source='Web client', outcome='observed', view_type=view,
                                  action_name=method, search_structure=json.dumps(safe))
        return True


class Users(models.Model):
    _inherit = 'res.users'

    @api.model
    def _update_last_login(self):
        result = super()._update_last_login()
        self.env['global.audit.log']._record_activity('login', record_id=self.env.uid,
                                                     action_name='Credentials accepted')
        return result
