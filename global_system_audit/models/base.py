import json
import logging

from markupsafe import Markup
from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)

# Internal communication, sessions, and binary payloads are intentionally excluded.
EXCLUDED_PREFIXES = ('global.audit.', 'mail.', 'bus.', 'ir.attachment',
                     'ir.logging', 'ir.sessions', 'res.users.apikeys', 'auth.')
SECRET_PARTS = ('password', 'passwd', 'secret', 'token', 'api_key', 'apikey',
                'credential', 'private_key', 'access_key', 'authorization', 'otp')
TECHNICAL_PREFIXES = ('ir.', 'base.automation', 'res.users', 'res.groups',
                      'res.config', 'res.company', 'studio.')


class Base(models.AbstractModel):
    _inherit = 'base'

    def _global_audit_enabled(self):
        return (not self.env.context.get('install_mode')
                and not self.env.context.get('_global_audit_internal')
                and self.env.registry.ready
                and not self._transient and self._auto
                and not self._name.startswith(EXCLUDED_PREFIXES)
                and 'global.audit.log' in self.env.registry.models)

    def _global_audit_snapshot(self, names):
        result = {}
        for name in names:
            field = self._fields.get(name)
            if not field or not field.store or name in (
                'id', 'create_uid', 'create_date', 'write_uid', 'write_date'
            ):
                continue
            if field.type == 'binary' or any(p in name.lower() for p in SECRET_PARTS):
                continue
            # Configuration values and executable code may contain arbitrary secrets.
            if self._name == 'ir.config_parameter' and name == 'value':
                continue
            if name in ('code', 'arch', 'arch_db', 'arch_prev', 'body_html'):
                continue
            try:
                value = self[name]
                if field.type in ('one2many', 'many2many', 'many2one'):
                    value = sorted(value.ids) if field.type != 'many2one' else (value.id or False)
                result[name] = value
            except Exception:
                # Restricted/unavailable fields are not read with elevated privileges.
                continue
        return result

    def _global_audit_emit(self, operation, changes, record_id, record_name, actor):
        if not changes and operation == 'write':
            return
        details = json.dumps(changes, default=str, ensure_ascii=False, indent=2)
        # Central logging is deliberately fail-closed for successful captured operations.
        logs = self.env['global.audit.log'].sudo().with_context(
            _global_audit_internal=True, mail_create_nolog=True,
            mail_create_nosubscribe=True, tracking_disable=True)
        log = logs.create({
            'model_name': self._name, 'record_id': record_id,
            'record_name': record_name, 'actor_id': actor.id,
            'actor_name': actor.name, 'operation': operation, 'details': details,
            'category': 'technical' if self._name.startswith(TECHNICAL_PREFIXES) else 'business',
        })
        summary = Markup('<p><b>%s</b> — %s (#%s)</p><p>User: %s</p>') % (
            operation.title(), self._name, record_id, actor.name)
        # Audit chatter contains details; source chatter contains only a generic event.
        # This avoids exposing group-restricted field values to record followers.
        try:
            with self.env.cr.savepoint():
                log._message_log(body=summary + Markup('<pre>%s</pre>') % details,
                                 author_id=actor.partner_id.id)
        except Exception:
            _logger.warning('Audit chatter failed for log %s', log.id, exc_info=True)
        if operation != 'unlink' and 'message_ids' in self._fields and hasattr(self, '_message_log'):
            try:
                with self.env.cr.savepoint():
                    self.with_context(_global_audit_internal=True)._message_log(
                        body=summary, author_id=actor.partner_id.id)
            except Exception:
                _logger.warning('Source chatter failed for %s:%s', self._name, record_id,
                                exc_info=True)

    @api.model_create_multi
    def create(self, vals_list):
        enabled = self._global_audit_enabled()
        actor = self.env.user
        records = super().create(vals_list)
        if enabled:
            for record, vals in zip(records, vals_list):
                snapshot = record._global_audit_snapshot(vals)
                record._global_audit_emit('create', {
                    name: {'new': value} for name, value in snapshot.items()
                }, record.id, str(snapshot.get('name') or '%s #%s' % (record._name, record.id)), actor)
        return records

    def write(self, vals):
        if not self._global_audit_enabled():
            return super().write(vals)
        actor = self.env.user
        before = {record.id: record._global_audit_snapshot(vals) for record in self}
        result = super().write(vals)
        for record in self.exists():
            old = before[record.id]
            new = record._global_audit_snapshot(vals)
            changes = {name: {'old': old[name], 'new': value}
                       for name, value in new.items() if name in old and old[name] != value}
            for name in vals:
                if name in ('arch', 'arch_db', 'arch_prev', 'code', 'body_html') or (
                    self._name == 'ir.config_parameter' and name == 'value'
                ) or any(p in name.lower() for p in SECRET_PARTS):
                    changes[name] = {'note': 'Write requested; values withheld'}
            operation = 'write'
            if 'active' in changes and changes['active'].get('old') != changes['active'].get('new'):
                operation = 'unarchive' if new['active'] else 'archive'
            record._global_audit_emit(operation, changes, record.id,
                                      str(new.get('name') or old.get('name') or '%s #%s' % (record._name, record.id)), actor)
        return result

    def unlink(self):
        if not self._global_audit_enabled():
            return super().unlink()
        actor = self.env.user
        snapshots = [(r.id, r._global_audit_snapshot(r._fields)) for r in self]
        result = super().unlink()
        for record_id, old in snapshots:
            self._global_audit_emit('unlink', {k: {'old': v} for k, v in old.items()},
                                    record_id, str(old.get('name') or '%s #%s' % (self._name, record_id)), actor)
        return result
