import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError

# Explicit business adapters: no arbitrary model or field execution.
ADAPTERS = {
    'sales': ('sale.order', 'sales_team.group_sale_salesman', ('sales', 'sale', 'quotation', 'quotations', 'বিক্রি', 'সেলস', 'কোটেশন'), 'date_order', ('name', 'state', 'date_order'), ('sale',), ('draft', 'sent')),
    'purchase': ('purchase.order', 'purchase.group_purchase_user', ('purchase', 'rfq', 'rfqs', 'ক্রয়', 'ক্রয়', 'পারচেজ'), 'date_order', ('name', 'state', 'date_order'), ('purchase', 'done'), ('draft', 'sent', 'to approve')),
    'inventory': ('stock.picking', 'stock.group_stock_user', ('inventory', 'delivery', 'deliveries', 'transfer', 'transfers', 'স্টক', 'ডেলিভারি'), 'scheduled_date', ('name', 'state', 'scheduled_date'), ('done',), ('waiting', 'confirmed', 'assigned')),
    'crm': ('crm.lead', 'sales_team.group_sale_salesman', ('crm', 'lead', 'leads', 'opportunity', 'opportunities', 'লিড'), 'create_date', ('name', 'type', 'create_date'), (), ()),
    'project': ('project.task', 'project.group_project_user', ('project', 'task', 'tasks', 'প্রজেক্ট', 'টাস্ক'), 'create_date', ('name', 'create_date'), (), ()),
    'manufacturing': ('mrp.production', 'mrp.group_mrp_user', ('manufacturing', 'production', 'ম উৎপাদন', 'উৎপাদন'), 'date_start', ('name', 'state', 'date_start'), ('done',), ('draft', 'confirmed', 'progress', 'to_close')),
}


def contains(text, words):
    return any(re.search(r'(?<!\w)' + re.escape(word) + r'(?!\w)', text) for word in words)


class AiAssistant(models.AbstractModel):
    _name = 'ai.assistant.service'
    _description = 'Read-only Business Assistant'

    @api.model
    def _available(self):
        result = {}
        for key, adapter in ADAPTERS.items():
            name, group = adapter[:2]
            if name in self.env and self.env.ref(group, raise_if_not_found=False):
                if self.env.user.has_group(group) and self.env[name].has_access('read'):
                    result[key] = adapter
        return result

    @api.model
    def ask(self, question):
        if self.env.su or not self.env.user.has_group('base.group_user'):
            raise AccessError(_('Use an internal user account.'))
        if not isinstance(question, str) or not question.strip() or len(question) > 2000:
            raise ValidationError(_('Enter a question of up to 2000 characters.'))
        safe = self.with_context({}, allowed_company_ids=[self.env.user.company_id.id],
                                 lang=self.env.user.lang, tz=self.env.user.tz)
        return safe._answer(question.casefold().strip())

    @api.model
    def _answer(self, q):
        available = self._available()
        def reply(answer, data=None):
            return {'answer': answer, 'data': data}
        if contains(q, ('delete', 'update', 'create', 'write', 'cancel', 'post', 'approve', 'confirm', 'মুছে', 'তৈরি')):
            return reply(_('Read-only assistant. Business actions are not supported.'))
        if q in ('help', 'modules', 'hi', 'hello', 'সাহায্য', 'মডিউল'):
            return reply(_('Available assistant modules: %s') % (', '.join(available) or _('None')),
                         {'examples': ['sales count', 'pending purchase list', 'sales count today', 'sales count this month']})
        matched = [key for key, a in ADAPTERS.items() if contains(q, a[2])]
        if len(matched) != 1:
            return reply(_('Choose one module. Type help for examples.'))
        key = matched[0]
        if key not in available:
            return reply(_('This module is not available to your account.'))
        a = available[key]
        model = self.env[a[0]]
        model.check_access('read')
        visible = model.fields_get(attributes=['type'])
        domain = []
        if 'company_id' in visible:
            domain.append(('company_id', '=', self.env.company.id))
        # Recognize only a small documented grammar; never silently ignore filters.
        count_words = ('count', 'how many', 'কয়টি', 'কতগুলো', 'koyta', 'koto')
        list_words = ('list', 'show', 'দেখাও', 'dekhao')
        pending = ('pending', 'draft', 'quotation', 'quotations', 'rfq', 'rfqs', 'পেন্ডিং', 'কোটেশন')
        confirmed = ('confirmed', 'done', 'completed', 'কনফার্ম')
        today_words = ('today', 'আজ', 'aj', 'ajker')
        month_words = ('this month', 'এই মাসে', 'ei mashe')
        is_count = contains(q, count_words)
        is_list = contains(q, list_words)
        if is_count == is_list:
            return reply(_('Specify count or list. Type help for examples.'))
        remaining = q
        for word in sorted(set(a[2] + count_words + list_words + pending + confirmed + today_words + month_words + ('orders', 'order', 'records', 'record', 'please', 'the', 'of')), key=len, reverse=True):
            remaining = re.sub(r'(?<!\w)' + re.escape(word) + r'(?!\w)', ' ', remaining)
        if remaining.strip(' ?!.,।'):
            return reply(_('Unsupported filter or question. Type help for supported examples.'))
        p, c = contains(q, pending), contains(q, confirmed)
        if p or c:
            if p and c or not (a[6] if p else a[5]) or 'state' not in visible:
                return reply(_('That status filter is not supported.'))
            # Draft specifically means draft; pending includes other open states.
            states = ('draft',) if contains(q, ('draft',)) else a[6] if p else a[5]
            domain.append(('state', 'in', list(states)))
        today, month = contains(q, today_words), contains(q, month_words)
        if today or month:
            if today and month or a[3] not in visible:
                return reply(_('That date filter is not supported.'))
            day = fields.Date.context_today(self)
            start = day.replace(day=1) if month else day
            end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) if month else day + timedelta(days=1)
            tz = ZoneInfo(self.env.user.tz or 'UTC')
            utc = ZoneInfo('UTC')
            bounds = [datetime.combine(d, time.min, tzinfo=tz).astimezone(utc).replace(tzinfo=None) for d in (start, end)]
            domain.extend([(a[3], '>=', fields.Datetime.to_string(bounds[0])), (a[3], '<', fields.Datetime.to_string(bounds[1]))])
        if is_count:
            return reply(_('Matching records: %s') % model.search_count(domain))
        selected = [f for f in a[4] if f in visible and model._fields[f].store and not model._fields[f].compute and not model._fields[f].related]
        if not selected:
            return reply(_('No supported fields are accessible.'))
        rows = model.search(domain, limit=51).read(selected, load=None)
        return reply(_('Matching records (up to 50).'), {'records': rows[:50], 'truncated': len(rows) > 50})


SAFE_TYPES = {"char", "selection", "boolean", "integer", "float", "monetary", "date", "datetime"}
BLOCKED = {"res.users", "res.groups", "ir.config_parameter", "ir.attachment"}

class AiPolicy(models.Model):
    _name = 'ai.assistant.policy'
    _description = 'AI Assistant Data Policy'

    name = fields.Char(string='Name', required=True)
    active = fields.Boolean(string='Active', default=True)
    model_id = fields.Many2one('ir.model', string='Model', required=True, ondelete='cascade')
    field_ids = fields.Many2many('ir.model.fields', string='Allowed Fields', required=True)
    group_ids = fields.Many2many('res.groups', string='Allowed Groups', required=True)
    instructions = fields.Text(string='User Guidance')

    @api.constrains('model_id', 'field_ids', 'group_ids')
    def _check_policy(self):
        for rec in self:
            name = rec.model_id.model
            if name in BLOCKED or name.startswith(('ir.', 'ai.assistant.', 'mail.')):
                raise ValidationError(_('This model is not eligible.'))
            if not rec.group_ids or not rec.field_ids:
                raise ValidationError(_('Select groups and fields.'))
            for field in rec.field_ids:
                if field.model != name or field.ttype not in SAFE_TYPES or not field.store:
                    raise ValidationError(_('Only stored scalar fields on the selected model are supported.'))


