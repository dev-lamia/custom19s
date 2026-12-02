import json
import logging
import re
from urllib.parse import urlsplit

from odoo.http import request

from markupsafe import Markup
from odoo import api, fields, models, _
from odoo.tools import html2plaintext

from .view_diff import semantic_changes
from .report_diff import report_changes
from .code_diff import counts_html, diff_html, pretty as code_pretty
from lxml import etree

_logger = logging.getLogger(__name__)

# Internal communication, sessions, and binary payloads are intentionally excluded.
EXCLUDED_PREFIXES = ('global.audit.', 'chatter.log.', 'mail.', 'bus.', 'ir.attachment',
                     'ir.logging', 'ir.sessions', 'res.users.apikeys', 'auth.')
SECRET_PARTS = ('password', 'passwd', 'secret', 'token', 'api_key', 'apikey',
                'credential', 'private_key', 'access_key', 'authorization', 'otp',
                'session_id', 'csrf', 'signature', 'pin_code')
INTERNAL_FIELDS = {'id', 'create_uid', 'create_date', 'write_uid', 'write_date',
                   '__last_update', 'message_main_attachment_id', 'message_follower_ids',
                   'message_ids', 'website_message_ids', 'activity_ids', 'access_url',
                   'access_warning', 'arch_blob', 'arch_prev'}
VISIBLE_TYPES = {'char', 'text', 'html', 'boolean', 'selection', 'integer', 'float',
                 'monetary', 'date', 'datetime', 'many2one', 'many2many', 'one2many', 'binary'}
# Groups every internal user has; internal chatter notes are only shown to
# internal users, so these do not hide a value from any note reader.
INTERNAL_ONLY_GROUPS = {'base.group_user'}
# Customizations: posted in the model's Customization Log, and in the chatter of
# the saved form Studio was opened from (when there is one).
CUSTOMIZATION_MODELS = ('ir.ui.menu', 'ir.ui.view', 'ir.model.fields',
                        'ir.model.fields.selection', 'ir.actions.act_window',
                        'ir.actions.report', 'ir.actions.server', 'base.automation',
                        'ir.model.access', 'ir.rule')
# Customization fields whose values are shown; expressions and code never are.
TECH_VALUE_TYPES = {'char', 'boolean', 'selection', 'integer', 'many2one', 'many2many',
                    'reference'}
TECH_HIDDEN_PARTS = ('domain', 'code', 'context', 'expr', 'arch', 'compute', 'depends',
                     'help', 'xml', 'key', 'binding', 'filter')
# Code-like customization fields: shown as previous/new code in the
# Customization Log only (never in business record chatter).
CODE_FIELD_NAMES = {'arch_db', 'code', 'compute', 'depends', 'related', 'domain',
                    'domain_force', 'context', 'filter_domain', 'filter_pre_domain',
                    'print_report_name', 'attachment', 'help'}
# Bookkeeping fields Odoo updates on every view save; never a change by itself.
VIEW_NOISE_FIELDS = {'arch', 'arch_prev', 'arch_blob', 'arch_updated', 'arch_fs', 'arch_base',
                     'model_data_id', 'xml_id'}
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

    def _global_audit_skip_field(self, name, field, explicit=False):
        """True if a field must not be logged.

        ``explicit``: the field was written directly by the user (create/write
        values). Non-stored fields are then kept when they have an inverse, e.g.
        product Cost on the product template form.
        """
        if not field:
            return True
        groups = {group.strip() for group in (field.groups or '').split(',') if group.strip()}
        return ((not field.store and not (explicit and field.inverse))
                or bool(groups - INTERNAL_ONLY_GROUPS)
                or name in INTERNAL_FIELDS
                or name.startswith(('message_', 'activity_'))
                or any(part in name.lower() for part in SECRET_PARTS)
                or (self._name == 'ir.config_parameter' and name == 'value')
                or name in ('code', 'arch', 'arch_db', 'body_html'))

    def _global_audit_snapshot(self, names, explicit=False):
        result = {}
        for name in names:
            field = self._fields.get(name)
            if self._global_audit_skip_field(name, field, explicit):
                continue
            try:
                source = self.with_user(self.env.uid).sudo(False)
                source.check_access('read')
                value = source[name]
                if field.type in ('one2many', 'many2many', 'many2one'):
                    # Do not resolve related names using elevated permissions.
                    related = value.with_user(self.env.uid).sudo(False).with_context(active_test=False)
                    if related:
                        related.check_access('read')
                    value = {'relation': [[r.id, str(r.display_name or '')]
                                          for r in related.sorted('id')]}
                elif field.type == 'reference':
                    related = value.with_user(self.env.uid).sudo(False) if value else None
                    if related:
                        related.check_access('read')
                    value = {'relation': [[related.id, str(related.display_name or '')]]
                                         if related else []}
                elif field.type == 'selection':
                    labels = dict(field._description_selection(self.env))
                    label = labels.get(value, value)
                    if self._name == 'ir.model.fields' and name == 'ttype' and value:
                        label = self._global_audit_field_type_label(value)
                    value = {'selection': value, 'label': label}
                elif field.type == 'html':
                    value = html2plaintext(value or '')
                elif field.type == 'binary':
                    # Never retain raw attachment bytes.
                    value = {'binary': bool(value)}
                result[name] = value
            except Exception:
                continue
        return result

    def _global_audit_emit(self, operation, changes, record_id, record_name, actor,
                           view_notes=None, affected_model=None, code_changes=None):
        if not changes and operation == 'write' and not view_notes and not code_changes:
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
        title = self._global_audit_title(operation, changes)
        # Publish supported, non-group-restricted values in internal notes.
        lines = []
        for name, change in changes.items():
            field = self._fields.get(name)
            if self._global_audit_skip_field(name, field, explicit=operation != 'unlink'):
                continue
            if (not self._name.startswith(TECHNICAL_PREFIXES) and operation == 'write'
                    and getattr(field, 'tracking', False) and self._global_audit_has_chatter()
                    and field.type not in ('one2many', 'many2many', 'binary', 'html')
                    and not self.env.context.get('tracking_disable')
                    and not self.env.context.get('mail_notrack')):
                continue
            label = field.string or name
            if self._name in CUSTOMIZATION_MODELS and self._global_audit_tech_visible(name, field):
                if operation == 'create' and not self._global_audit_has_value(change.get('new')):
                    continue
                lines.append(self._global_audit_line(label, change, name))
            elif not self._name.startswith(TECHNICAL_PREFIXES) and field.type in VISIBLE_TYPES:
                lines.append(self._global_audit_line(label, change, name))
            elif self._name.startswith(TECHNICAL_PREFIXES) and operation == 'write':
                lines.append(Markup('<li>%s: changed</li>') % label)
        # Compact internal note; never expose raw view architecture.
        if self._name == 'ir.ui.view':
            # On creation the XML summary says it all; field values are noise.
            field_lines = list(lines) if operation != 'create' else []
            note_lines = [Markup('<p><strong>%s:</strong> %s</p>') % (heading, detail)
                          for heading, detail in (view_notes or [])]
            arch_changed = any((old or '') != (new or '') for _label, old, new in (code_changes or []))
            if operation == 'write' and not note_lines and not field_lines and not arch_changed:
                return  # saved without any real change
            view_label = self._global_audit_view_label(record_name)
            identity = self._global_audit_view_identity()
            grey = 'color: #6e7781'
            report = self._global_audit_report_record() if self._global_audit_is_report() else None
            header = []
            if report:
                header.append(Markup('<p style="margin: 0"><strong>%s:</strong> %s <span style="%s">(%s)</span></p>') % (
                    _('Report'), report.name, grey, report.report_name))
            header.append(Markup('<p style="margin: 0"><strong>%s:</strong> %s%s</p>') % (
                _('Template') if report or self._global_audit_is_report() else _('View'), view_label,
                Markup(' <span style="%s">(%s)</span>') % (grey, identity) if identity else ''))
            items = [Markup('<li><strong>%s:</strong> %s</li>') % (heading, detail)
                     for heading, detail in (view_notes or [])]
            items += [Markup(str(line)) for line in field_lines]
            if not items:
                items = [Markup('<li><strong>%s</strong></li>') % (
                    {'create': _('View Created'), 'unlink': _('View Deleted'),
                     'archive': _('View Archived'), 'unarchive': _('View Unarchived')}.get(
                        operation, _('View XML Changed')))]
            body = Markup('').join(header) + Markup('<ul style="margin: 6px 0">%s</ul>') % Markup('').join(items)
        else:
            body = Markup('<p><strong>%s</strong>%s</p>') % (
                title, (' — ' + record_name) if self._name.startswith(TECHNICAL_PREFIXES) else '')
            if lines:
                body += Markup('<ul>') + Markup('').join(lines) + Markup('</ul>')
        target = self if operation != 'unlink' and self._global_audit_has_chatter() else None
        targets = []  # (chatter record, include code)
        customization_log = None
        if self._name in CUSTOMIZATION_MODELS:
            if affected_model is not None:
                customization_log = self._global_audit_customization_log(affected_model)
            target = self._global_audit_studio_target(actor)
            if target:
                targets.append((target.with_user(actor), False))
            if customization_log:
                targets.append((customization_log, True))
        elif self._name.startswith(TECHNICAL_PREFIXES):
            target = None
        elif target:
            targets.append((target.with_user(actor), False))
        if self._name == 'ir.ui.view' and operation != 'unlink' and self._global_audit_is_report():
            if not view_notes or self._global_audit_is_backup():
                return
        code_changes = [change for change in (code_changes or []) if change[1] != change[2]]
        if not (lines or code_changes or operation != 'write'):
            return
        if self._name in CUSTOMIZATION_MODELS:
            body += Markup('<p style="color: #6e7781; margin: 0"><em>%s</em></p>') % (
                self._global_audit_source_line(actor))
        for chatter, with_code in targets:
            note = body
            if code_changes and with_code:
                note += self._global_audit_code_body(code_changes)
            elif code_changes and customization_log:
                note += Markup('<p><em>%s</em></p>') % _(
                    'Previous and new code: see the Customization Log of this model.')
            try:
                with self.env.cr.savepoint():
                    message = chatter.with_context(_global_audit_internal=True)._message_log(
                        body=note, author_id=actor.partner_id.id)
                    if code_changes and with_code:
                        self._global_audit_attach_code(message, chatter, code_changes, record_name)
            except Exception:
                _logger.warning('Chatter note failed for %s:%s', self._name, record_id,
                                exc_info=True)

    def _global_audit_view_identity(self):
        """Technical ID of a view (e.g. quality_control.quality_check_view_tree)."""
        if self._name != 'ir.ui.view' or len(self) != 1 or not self.exists():
            return ''
        try:
            identity = self.sudo().get_external_id().get(self.id) or self.sudo().key or ''
            return '' if identity.startswith('gen_key.') else identity
        except Exception:
            return ''

    @api.model
    def _global_audit_source_line(self, actor):
        """Who and how: 'By Administrator (admin) via Studio · /web_studio/edit_view'."""
        who = '%s (%s)' % (actor.name, actor.login) if actor.login else actor.name
        how, where = self._global_audit_source()
        text = _('By %(who)s via %(how)s', who=who, how=how)
        return '%s · %s' % (text, where) if where else text

    @api.model
    def _global_audit_source(self):
        if self.env.context.get('import_file'):
            return _('Import'), ''
        try:
            if not request or not request.httprequest:
                return _('server code (script, scheduled action or automation)'), ''
        except RuntimeError:
            return _('server code (script, scheduled action or automation)'), ''
        http = request.httprequest
        path = http.path or ''
        referer = urlsplit(http.headers.get('Referer', '')).path
        if (http.headers.get('X-Chatter-Studio') == '1' or path.startswith('/web_studio')
                or 'studio' in referer):
            return _('Studio'), path
        if path.startswith('/web/dataset/call_kw') or path.startswith('/json/'):
            method = path.rstrip('/').rsplit('/', 1)[-1]
            return _('the web client'), '%s · %s' % (referer or '-', method)
        return _('a web request'), path

    @api.model
    def _global_audit_unique_code(self, code_changes):
        """Drop repeated diffs, e.g. a standalone Studio report copy whose own XML
        and effective template are the same document."""
        seen, unique = set(), []
        for label, old, new in code_changes:
            key = (code_pretty(old).strip(), code_pretty(new).strip())
            if key in seen or key[0] == key[1]:
                continue
            seen.add(key)
            unique.append((label, old, new))
        return unique

    @api.model
    def _global_audit_code_body(self, code_changes):
        parts = []
        for label, old, new in self._global_audit_unique_code(code_changes):
            box, added, removed, cut = diff_html(old, new)
            if not box:
                continue
            parts.append(Markup('<p style="margin: 12px 0 0 0"><strong>%s</strong> · %s %s</p>') % (
                _('Code'), label, counts_html(added, removed)))
            parts.append(box)
            if cut:
                parts.append(Markup('<p style="color: #6e7781"><em>%s</em></p>') % _(
                    '%s more lines: see the attached previous and new code.', cut))
        return Markup('').join(parts)

    def _global_audit_attach_code(self, message, chatter, code_changes, record_name):
        """Attach the full previous and new code to the Customization Log note."""
        base = re.sub(r'[^\w.-]+', '_', record_name or self._name).strip('_')[:60] or 'code'
        attachments = self.env['ir.attachment'].sudo()
        for label, old, new in self._global_audit_unique_code(code_changes):
            is_xml = (old or new or '').lstrip().startswith('<')
            suffix = re.sub(r'[^\w]+', '_', label).strip('_').lower()
            for kind, value in (('previous', old), ('new', new)):
                if not value:
                    continue
                attachments |= attachments.create({
                    'name': '%s_%s_%s.%s' % (kind, base, suffix, 'xml' if is_xml else 'txt'),
                    'raw': code_pretty(value).encode(),
                    'mimetype': 'text/plain',
                    'res_model': chatter._name, 'res_id': chatter.id,
                })
        if attachments and message:
            message.sudo().attachment_ids = [(6, 0, (message.sudo().attachment_ids | attachments).ids)]

    def _global_audit_code_snapshot(self, names):
        """Code-like values (architecture, Python code, domains) of a customization."""
        if self._name not in CUSTOMIZATION_MODELS or len(self) != 1:
            return {}
        result = {}
        wanted = {'arch_db' if name in ('arch', 'arch_base', 'arch_db') else name for name in names}
        record = self.sudo()
        for name in wanted:
            field = self._fields.get(name)
            if (not field or not field.store or field.type not in ('text', 'char', 'html')
                    or not (name in CODE_FIELD_NAMES
                            or any(part in name for part in TECH_HIDDEN_PARTS))):
                continue
            try:
                result[name] = str(record[name] or '')
            except Exception:
                continue
        return result

    def _global_audit_code_changes(self, before, after, report_before=None, report_after=None):
        changes = []
        for name in sorted(set(before) | set(after)):
            old, new = before.get(name, ''), after.get(name, '')
            if old != new:
                field = self._fields.get(name)
                if name == 'arch_db':
                    label = _('Template XML') if self._global_audit_is_report() else _('View XML')
                else:
                    label = field.string or name
                changes.append((label, old, new))
        if report_before and report_after and report_before[0] != report_after[0]:
            changes.append((_('Report Template'), report_before[0], report_after[0]))
        return changes

    def _global_audit_report_record(self):
        """Report action that prints this QWeb template (Studio report editor)."""
        if self._name != 'ir.ui.view' or len(self) != 1 or not self.exists():
            return None
        keys, view, seen = set(), self, set()
        while view and view.id not in seen:
            seen.add(view.id)
            if view.key:
                keys.add(view.key)
            view = view.inherit_id
        keys |= {key[:-len('_document')] for key in keys if key.endswith('_document')}
        reports = self.env['ir.actions.report'].sudo()
        views = self.env['ir.ui.view'].sudo().with_context(active_test=False)
        # Studio copies report templates; follow t-call up to the report's main
        # template (e.g. report_saleorder -> report_saleorder_document copy).
        for _depth in range(3):
            if not keys:
                return None
            report = reports.search([('report_name', 'in', sorted(keys))], limit=1)
            if report:
                return report
            leaves = [('arch_db', 'ilike', pattern % key) for key in sorted(keys)
                      for pattern in ('t-call="%s"', "t-call='%s'")]
            callers = views.search(['|'] * (len(leaves) - 1) + leaves, limit=20)
            keys = {view.key for view in callers if view.key} - keys
        return None

    @api.model
    def _global_audit_field_type_label(self, ttype):
        """Readable field type, e.g. 'Text' for char, as in the field form."""
        label = {'char': 'Text', 'text': 'Multiline Text', 'html': 'Html', 'boolean': 'Checkbox',
                 'integer': 'Integer', 'float': 'Decimal', 'monetary': 'Monetary',
                 'date': 'Date', 'datetime': 'Date & Time', 'selection': 'Selection',
                 'many2one': 'Many2One', 'many2many': 'Many2Many', 'one2many': 'One2Many',
                 'binary': 'File', 'json': 'Json', 'properties': 'Properties',
                 'reference': 'Reference'}.get(ttype)
        return label or ttype

    @api.model
    def _global_audit_tech_visible(self, name, field):
        return field.type in TECH_VALUE_TYPES and not any(part in name for part in TECH_HIDDEN_PARTS)

    @api.model
    def _global_audit_has_value(self, value):
        if isinstance(value, dict):
            if 'relation' in value:
                return bool(value['relation'])
            if 'selection' in value:
                return bool(value['selection'])
            if 'binary' in value:
                return value['binary']
        return value not in (False, None, '', 0)

    def _global_audit_customization_log(self, model_name):
        if 'chatter.log.model' not in self.env.registry.models:
            return None
        try:
            with self.env.cr.savepoint():
                return self.env['chatter.log.model']._get_for_model(model_name) or None
        except Exception:
            _logger.warning('Customization log unavailable for %s', model_name, exc_info=True)
            return None

    def _global_audit_in_studio(self):
        try:
            if not request or not request.httprequest:
                return False
        except RuntimeError:
            return False
        headers = request.httprequest.headers
        return (headers.get('X-Chatter-Studio') == '1'
                or 'studio' in urlsplit(headers.get('Referer', '')).path)

    def _global_audit_safe_affected_model(self):
        if self._name not in CUSTOMIZATION_MODELS:
            return None
        try:
            return self._global_audit_affected_model()
        except Exception:
            _logger.debug('Affected model unresolved for %s', self, exc_info=True)
            return None

    def _global_audit_affected_model(self):
        """Model a customization belongs to: a model name, '' for General, None to skip."""
        self.ensure_one()
        name = self._name
        if name == 'ir.ui.view':
            if self.type != 'qweb':
                return self.model or ''
            report = self._global_audit_report_record()
            if report:
                return report.model
            return '' if self._global_audit_in_studio() else None
        if name == 'ir.model.fields':
            return self.model or ''
        if name == 'ir.model.fields.selection':
            return self.field_id.model or ''
        if name == 'ir.actions.act_window':
            return self.res_model or ''
        if name == 'ir.actions.report':
            return self.model or ''
        if name in ('ir.actions.server', 'base.automation', 'ir.model.access', 'ir.rule'):
            return self.sudo().model_id.model or ''
        if name == 'ir.ui.menu':
            action = self.sudo().action
            if action and action._name == 'ir.actions.act_window':
                return action.res_model or ''
            return ''
        return None

    def _global_audit_view_label(self, fallback):
        """Readable view name, e.g. "Form view of Product", without XML ids."""
        if self._name != 'ir.ui.view' or len(self) != 1 or not self.exists():
            return fallback
        model = self.env['ir.model']._get(self.model) if self.model else None
        kind = dict(self._fields['type']._description_selection(self.env)).get(
            self.type, self.type or '')
        if model:
            return _('%(kind)s view of %(model)s', kind=kind, model=model.name)
        return fallback

    def _global_audit_has_chatter(self):
        return len(self) == 1 and 'message_ids' in self._fields and hasattr(self, '_message_log')

    def _global_audit_studio_target(self, actor):
        # Route per request; never use a session-wide last active record.
        try:
            if not request or not request.httprequest:
                return None
        except RuntimeError:
            return None
        if not actor.has_group('base.group_system'):
            return None
        headers = request.httprequest.headers
        hint = (headers.get('X-Chatter-Form-Model') or '').strip()
        candidates = ((headers.get('X-Chatter-Form-Path', ''), hint),
                      (urlsplit(headers.get('Referer', '')).path, ''))
        for path, model_hint in candidates:
            try:
                target = self._global_audit_route_record(path, model_hint, actor)
            except Exception:
                _logger.debug('Chatter form resolution failed', exc_info=True)
                target = None
            if target:
                return target
        return None

    @api.model
    def _global_audit_route_model(self, segment, actor):
        """Model behind one Odoo 17+ URL segment, or None.

        Supported: action-<id>, action-<module.xmlid>, <action path>,
        <model.name> and m-<model>.
        """
        actions = self.env['ir.actions.actions'].with_user(actor)
        action = actions.browse()
        if segment.startswith('action-'):
            key = segment[len('action-'):]
            if key.isdigit():
                action = actions.browse(int(key)).exists()
            elif '.' in key:
                record = self.env.ref(key, raise_if_not_found=False)
                if record and record._name.startswith('ir.actions.'):
                    action = actions.browse(record.id).exists()
        elif segment.startswith('m-'):
            return segment[2:]
        elif '.' in segment:
            return segment
        elif re.fullmatch(r'[\w-]+', segment):
            action = actions.search([('path', '=', segment)], limit=1)
        if action and action.type == 'ir.actions.act_window':
            return self.env['ir.actions.act_window'].with_user(actor).browse(action.id).res_model
        return None

    @api.model
    def _global_audit_route_record(self, path, model_hint, actor):
        """Saved form record behind an /odoo/... route, checked for the actor."""
        if not path:
            return None
        segments = [part for part in path.split('/') if part]
        if not segments or segments[0] not in ('odoo', 'scoped_app'):
            return None
        segments = segments[1:]
        if segments and segments[-1] == 'studio':
            segments = segments[:-1]
        # The record is the last segment; its action/model is the one before it.
        if len(segments) < 2 or not segments[-1].isdigit() or segments[-2].isdigit():
            return None
        record_id = int(segments[-1])
        model = self._global_audit_route_model(segments[-2], actor)
        if model_hint:
            if model and model != model_hint:
                return None  # ambiguous: never risk posting on the wrong record
            model = model_hint
        if not model or model not in self.env.registry.models:
            return None
        target = self.env[model].with_user(actor).browse(record_id).exists()
        if not target or not target._global_audit_has_chatter():
            return None
        target.check_access('read')
        target.check_access('write')
        return target

    def _global_audit_title(self, operation, changes):
        if self._name == 'ir.ui.menu':
            if operation == 'create':
                return _('New Menu Created')
            if operation == 'unlink':
                return _('Menu Removed')
            if 'parent_id' in changes or 'sequence' in changes:
                return _('Menu Position Changed')
            if 'name' in changes:
                return _('Menu Label Changed')
        if self._name == 'ir.model.fields':
            if operation == 'create':
                return _('New Field Created')
            if operation == 'unlink':
                return _('Field Deleted')
            if 'field_description' in changes:
                return _('Field Label Changed')
        if self._name == 'ir.ui.view':
            return _('View Updated') if operation == 'write' else _('View Changed')
        if self._name in CUSTOMIZATION_MODELS:
            what = self._description
            return {'create': _('%s Created', what), 'write': _('%s Updated', what),
                    'unlink': _('%s Deleted', what), 'archive': _('%s Archived', what),
                    'unarchive': _('%s Unarchived', what)}[operation]
        return {'create': _('Record Created'), 'write': _('Record Updated'),
                'unlink': _('Record Deleted'), 'archive': _('Record Archived'),
                'unarchive': _('Record Unarchived')}[operation]

    def _global_audit_line(self, label, change, field_name=None):
        def display(value):
            if isinstance(value, dict):
                if 'relation' in value:
                    names = [item[1] or _('Unnamed') for item in value['relation']]
                    text = ', '.join(names[:12]) or _('None')
                    if len(names) > 12:
                        text += _(' (+%s more)') % (len(names) - 12)
                    return text[:240]
                if 'selection' in value:
                    return str(value['label'] or _('None'))
                if 'binary' in value:
                    return _('Attached') if value['binary'] else _('None')
            if value is True:
                return _('Yes')
            if value is False or value is None or value == '':
                field = self._fields.get(field_name)
                return _('No') if field and field.type == 'boolean' else _('None')
            if isinstance(value, float):
                return ('%.6f' % value).rstrip('0').rstrip('.') or '0'
            text = ' '.join(str(value).split())
            return text[:237] + '…' if len(text) > 240 else text
        if 'old' in change and 'new' in change:
            return Markup('<li>%s: %s → %s</li>') % (
                label, display(change['old']), display(change['new']))
        return Markup('<li>%s: %s</li>') % (
            label, display(change.get('new', change.get('old', _('Changed')))))

    def _global_audit_is_report(self):
        return self._name == 'ir.ui.view' and self.type == 'qweb'

    def _global_audit_is_backup(self):
        return 'web_studio_backup' in (self.name or '') or 'web_studio_backup' in (self.key or '')

    def _global_audit_report_snapshot(self):
        if not self or not self._global_audit_is_report():
            return None
        root = self
        seen = set()
        while root.inherit_id and root.id not in seen:
            seen.add(root.id)
            root = root.inherit_id
        try:
            with self.env.cr.savepoint():
                arch = root._get_combined_arch()
                return (etree.tostring(arch, encoding='unicode'), root.name or 'Report')
        except Exception:
            _logger.debug('Unable to resolve report architecture', exc_info=True)
            return None

    def _global_audit_report_notes(self, before):
        if self._global_audit_is_backup():
            return []
        after = self._global_audit_report_snapshot()
        if before and after:
            return report_changes(before[0], after[0], after[1])
        return [('Report Updated', 'Report template changed')]

    def _global_audit_view_notes(self, previous):
        if self._name != 'ir.ui.view':
            return None
        model = self.model
        labels = ({name: field.string for name, field in self.env[model]._fields.items()}
                  if model and model in self.env.registry.models else {})
        return semantic_changes(previous, self.arch_db, labels)

    @api.model_create_multi
    def create(self, vals_list):
        enabled = self._global_audit_enabled()
        actor = self.env.user
        report_before = {}
        if enabled and self._name == 'ir.ui.view':
            for index, vals in enumerate(vals_list):
                if vals.get('inherit_id'):
                    parent = self.browse(vals['inherit_id']).exists()
                    report_before[index] = parent._global_audit_report_snapshot()
        records = super().create(vals_list)
        if enabled:
            for index, (record, vals) in enumerate(zip(records, vals_list)):
                snapshot = record._global_audit_snapshot(vals, explicit=True)
                record._global_audit_emit('create', {
                    name: {'new': value} for name, value in snapshot.items()
                }, record.id, str(snapshot.get('name') or '%s #%s' % (record._name, record.id)), actor,
                    view_notes=(record._global_audit_report_notes(report_before.get(index))
                                if record._global_audit_is_report() else record._global_audit_view_notes('')),
                    affected_model=record._global_audit_safe_affected_model(),
                    code_changes=record._global_audit_code_changes(
                        {}, record._global_audit_code_snapshot(vals),
                        report_before.get(index),
                        record._global_audit_report_snapshot() if record._global_audit_is_report() else None))
        return records

    def write(self, vals):
        if not self._global_audit_enabled():
            return super().write(vals)
        if self._name == 'ir.ui.view':
            nested = set(self.env.context.get('_global_audit_view_ids') or ())
            if nested and set(self.ids) <= nested:
                # Internal re-write of a view already audited by the outer write
                # (Odoo stores `arch` through a second write): log it once.
                return super().write(vals)
        actor = self.env.user
        before = {record.id: record._global_audit_snapshot(vals, explicit=True) for record in self}
        previous_views = ({r.id: r.arch_db for r in self}
                          if self._name == 'ir.ui.view' else {})
        report_before = ({r.id: r._global_audit_report_snapshot() for r in self
                          if r._global_audit_is_report()} if self._name == 'ir.ui.view' else {})
        code_before = ({r.id: r._global_audit_code_snapshot(vals) for r in self}
                       if self._name in CUSTOMIZATION_MODELS else {})
        if self._name == 'ir.ui.view':
            outer_ids = tuple(set(self.env.context.get('_global_audit_view_ids') or ()) | set(self.ids))
            result = super(Base, self.with_context(_global_audit_view_ids=outer_ids)).write(vals)
        else:
            result = super().write(vals)
        for record in self.exists():
            old = before[record.id]
            new = record._global_audit_snapshot(vals, explicit=True)
            changes = {name: {'old': old[name], 'new': value}
                       for name, value in new.items() if name in old and old[name] != value}
            for name in vals:
                if self._name == 'ir.ui.view' and name in ('arch', 'arch_db'):
                    changes[name] = {'note': 'View architecture changed'}
            if self._name == 'ir.ui.view':
                for key in VIEW_NOISE_FIELDS:
                    changes.pop(key, None)
                if previous_views.get(record.id) == record.arch_db:
                    changes.pop('arch_db', None)
                else:
                    changes['arch_db'] = {'note': 'View architecture changed'}
            operation = 'write'
            if 'active' in changes and changes['active'].get('old') != changes['active'].get('new'):
                operation = 'unarchive' if new['active'] else 'archive'
            code_changes = record._global_audit_code_changes(
                code_before.get(record.id, {}), record._global_audit_code_snapshot(vals),
                report_before.get(record.id),
                record._global_audit_report_snapshot() if record.id in report_before else None,
            ) if self._name in CUSTOMIZATION_MODELS else []
            if not changes and not code_changes:
                continue
            record._global_audit_emit(operation, changes, record.id,
                                      str(record.display_name or '%s #%s' % (record._name, record.id)), actor,
                                      view_notes=(record._global_audit_report_notes(report_before.get(record.id))
                                                  if record._global_audit_is_report() else
                                                  record._global_audit_view_notes(previous_views.get(record.id))),
                                      affected_model=record._global_audit_safe_affected_model(),
                                      code_changes=code_changes)
        return result

    def unlink(self):
        if not self._global_audit_enabled():
            return super().unlink()
        actor = self.env.user
        snapshots = [(r.id, r._global_audit_snapshot(r._fields)) for r in self]
        affected = {r.id: r._global_audit_safe_affected_model() for r in self}
        code_before = ({r.id: r._global_audit_code_changes(r._global_audit_code_snapshot(r._fields), {})
                        for r in self} if self._name in CUSTOMIZATION_MODELS else {})
        result = super().unlink()
        for record_id, old in snapshots:
            self._global_audit_emit('unlink', {k: {'old': v} for k, v in old.items()},
                                    record_id, str(old.get('name') or '%s #%s' % (self._name, record_id)), actor,
                                    affected_model=affected.get(record_id),
                                    code_changes=code_before.get(record_id))
        return result
