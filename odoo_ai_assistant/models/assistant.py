import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError

# Explicit business adapters: no arbitrary model or field execution.
ADAPTERS = {
    'accounting': ('account.move', 'account.group_account_invoice', ('invoice', 'invoices', 'accounting', 'ইনভয়েস'), 'invoice_date', ('name', 'state', 'invoice_date', 'amount_total'), ('posted',), ('draft',)),
    'sales': ('sale.order', 'sales_team.group_sale_salesman', ('sales', 'sale', 'quotation', 'quotations', 'বিক্রি', 'সেলস', 'কোটেশন'), 'date_order', ('name', 'state', 'date_order', 'amount_total'), ('sale',), ('draft', 'sent')),
    'purchase': ('purchase.order', 'purchase.group_purchase_user', ('purchase', 'rfq', 'rfqs', 'ক্রয়', 'ক্রয়', 'পারচেজ'), 'date_order', ('name', 'state', 'date_order', 'amount_total'), ('purchase', 'done'), ('draft', 'sent', 'to approve')),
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
        if q in ('hi', 'hello', 'hey', 'হ্যালো'):
            return reply(_('Hello! Ask about your orders or type help.'))
        if q in ('help', 'modules', 'সাহায্য', 'মডিউল'):
            return reply(_('Available modules: %s') % (', '.join(available) or _('None')))
        reference = re.search(r'(?<!\w)(so[-/]?\d+|po[-/]?\d+|s\d{3,}|p\d{3,}|inv/[\w/-]+)(?!\w)', q)
        matched = [key for key, a in ADAPTERS.items() if contains(q, a[2])]
        if reference:
            ref = reference.group(1)
            key = 'accounting' if ref.startswith('inv/') else 'purchase' if ref.startswith('p') else 'sales'
            if matched and matched != [key]:
                return reply(_('Reference and module do not match.'))
        elif len(matched) == 1:
            key = matched[0]
        else:
            return reply(_('Choose one module or enter an order reference, e.g. SO-0113.'))
        if key not in available:
            return reply(_('This module is not available to your account.'))
        a = available[key]
        model = self.env[a[0]]
        model.check_access('read')
        visible = model.fields_get(attributes=['type'])
        domain = []
        if 'company_id' in model._fields:
            if 'company_id' not in visible:
                return reply(_('Company field is not accessible.'))
            domain.append(('company_id', '=', self.env.company.id))
        if key == 'accounting':
            if 'move_type' not in visible:
                return reply(_('Invoice type is not accessible.'))
            domain.append(('move_type', 'in', ['out_invoice', 'in_invoice', 'out_refund', 'in_refund']))
        count_words = ('count', 'how many', 'কয়টি', 'কতগুলো', 'koyta', 'koto')
        list_words = ('list', 'show', 'details', 'দেখাও', 'dekhao')
        total_words = ('total', 'sum', 'amount', 'মোট')
        avg_words = ('average', 'avg', 'গড়')
        pending = ('pending', 'draft', 'quotation', 'quotations', 'rfq', 'rfqs', 'পেন্ডিং', 'কোটেশন')
        confirmed = ('confirmed', 'done', 'completed', 'posted', 'কনফার্ম')
        today_words = ('today', 'আজ', 'aj', 'ajker')
        yesterday_words = ('yesterday', 'গতকাল')
        month_words = ('this month', 'এই মাসে', 'ei mashe')
        is_count = contains(q, count_words)
        is_list = contains(q, list_words)
        is_avg = contains(q, avg_words)
        is_total = contains(q, total_words) and not is_avg
        number = re.fullmatch(r'(?:sale|sales|purchase) orders? (\d+)(?: details)?', q)
        if reference or number:
            if 'name' not in visible:
                return reply(_('Reference field is not accessible.'))
            if reference:
                domain.append(('name', '=', reference.group(1).upper()))
                remaining = q[:reference.start()] + ' ' + q[reference.end():]
            else:
                digits = number.group(1)
                prefix = 'SO' if key == 'sales' else 'PO'
                candidates = [digits, prefix + '-' + digits, prefix + '-' + digits.zfill(4), prefix + digits.zfill(4), prefix[0] + digits.zfill(5)]
                domain.append(('name', 'in', candidates))
                remaining = ''
            is_list = True
        else:
            remaining = q
        if sum((is_count, is_list, is_avg, is_total)) != 1:
            return reply(_('Ask for count, list, total, average or an exact order reference.'))
        words = a[2] + count_words + list_words + total_words + avg_words + pending + confirmed + today_words + yesterday_words + month_words + ('orders', 'order', 'records', 'record', 'please', 'the', 'of', 'are', 'there', 'what', 'is', 'me', 'all', 'in', 'for', 'my', 'cancelled', 'canceled')
        # Do not silently interpret personal ownership as all visible records.
        if contains(q, ('my',)):
            if 'user_id' not in visible:
                return reply(_('Personal ownership filter is not supported for this module.'))
            domain.append(('user_id', '=', self.env.uid))
        for word in sorted(set(words), key=len, reverse=True):
            remaining = re.sub(r'(?<!\w)' + re.escape(word) + r'(?!\w)', ' ', remaining)
        if remaining.strip(' ?!.,।'):
            return reply(_('Unsupported filter. Type help for examples.'))
        p, c, cancelled = contains(q, pending), contains(q, confirmed), contains(q, ('cancelled', 'canceled'))
        if p or c or cancelled:
            states = ('cancel',) if cancelled else ('draft',) if contains(q, ('draft',)) else a[6] if p else a[5]
            if sum((p, c, cancelled)) > 1 or not states or 'state' not in visible:
                return reply(_('That status filter is not supported.'))
            domain.append(('state', 'in', list(states)))
        today, yesterday, month = contains(q, today_words), contains(q, yesterday_words), contains(q, month_words)
        if today or yesterday or month:
            if sum((today, yesterday, month)) > 1 or a[3] not in visible:
                return reply(_('That date filter is not supported.'))
            day = fields.Date.context_today(self)
            start = day.replace(day=1) if month else day - timedelta(days=1) if yesterday else day
            end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) if month else start + timedelta(days=1)
            if visible[a[3]]['type'] == 'date':
                bounds = [fields.Date.to_string(d) for d in (start, end)]
            else:
                tz = ZoneInfo(self.env.user.tz or 'UTC')
                bounds = [fields.Datetime.to_string(datetime.combine(d, time.min, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)) for d in (start, end)]
            domain.extend([(a[3], '>=', bounds[0]), (a[3], '<', bounds[1])])
        if is_count:
            return reply(_('Matching records: %s') % model.search_count(domain))
        if is_total or is_avg:
            if key not in ('sales', 'purchase', 'accounting') or not {'amount_total', 'currency_id'} <= visible.keys():
                return reply(_('Amount analytics are not supported for this module.'))
            rows = model.search(domain, limit=5001)
            if len(rows) > 5000:
                return reply(_('Too many records. Add a date or status filter.'))
            totals = {}
            for row in rows.read(['amount_total', 'currency_id'], load=None):
                currency = row['currency_id']
                total, count = totals.get(currency, (0, 0))
                totals[currency] = (total + row['amount_total'], count + 1)
            currencies = self.env['res.currency'].search([('id', 'in', list(totals))])
            labels = {cur.id: cur.name for cur in currencies}
            lines = []
            for currency, (total, count) in totals.items():
                label = labels.get(currency, _('Currency ID %s') % currency)
                lines.append('%s: %s' % (label, format(total / count if is_avg else total, ',.2f')))
            return reply((_('Average document amount:') if is_avg else _('Total document amount:')) + '\n' + ('\n'.join(lines) or _('No matching records.')))
        selected = [f for f in a[4] if f in visible and model._fields[f].store]
        if 'amount_total' in selected and 'currency_id' in visible:
            selected.append('currency_id')
        elif 'amount_total' in selected:
            selected.remove('amount_total')
        if not selected:
            return reply(_('No supported fields are accessible.'))
        rows = model.search(domain, limit=51).read(selected, load=None)
        currency_ids = list({row['currency_id'] for row in rows if row.get('currency_id')})
        currencies = self.env['res.currency'].search([('id', 'in', currency_ids)]) if currency_ids else self.env['res.currency']
        labels = {cur.id: cur.name for cur in currencies}
        formatted = []
        for row in rows[:50]:
            lines = []
            for field in selected:
                if field == 'currency_id':
                    continue
                value = row.get(field)
                if field == 'amount_total':
                    value = '%s %s' % (format(value, ',.2f'), labels.get(row['currency_id'], _('Currency ID %s') % row['currency_id']))
                lines.append('%s: %s' % (field.replace('_', ' ').title(), value if value is not False else '—'))
            formatted.append('\n'.join(lines))
        return reply(_('Showing %s records%s.') % (len(formatted), _(' (limited to 50)') if len(rows) > 50 else ''), {'items': formatted})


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


