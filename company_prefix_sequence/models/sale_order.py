from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    quotation_reference = fields.Char(
        string='Quotation',
        readonly=True,
        copy=False,
        index=True,
        tracking=True,
        help='Quotation reference kept when the quotation is confirmed into a Sales Order.',
    )

    @api.depends('name', 'state', 'quotation_reference', 'partner_id')
    @api.depends_context('sale_show_partner_name')
    def _compute_display_name(self):
        """Show the saved Q reference in quotation state, without renaming the SO.

        Odoo uses display_name in the breadcrumb and record labels. Keep
        the standard logic in every other state, including cancellation.
        """
        super()._compute_display_name()
        for order in self:
            if order.state in ('draft', 'sent') and order.quotation_reference:
                reference = order.quotation_reference
                if (
                    self.env.context.get('sale_show_partner_name')
                    and order.partner_id.name
                ):
                    reference = f'{reference} - {order.partner_id.name}'
                order.display_name = reference

    def _get_sequence_record(self, stage_code):
        xmlid_map = {
            'Q': 'company_prefix_sequence.seq_sale_quotation_global_yearly',
            'S': 'company_prefix_sequence.seq_sale_order_global_yearly',
        }
        sequence = self.env.ref(xmlid_map[stage_code], raise_if_not_found=False)
        if not sequence:
            raise UserError(_(
                'Global %s sequence not found. Please upgrade the module.'
            ) % ('quotation' if stage_code == 'Q' else 'sale order'))
        return sequence

    def _build_custom_reference(self, company, stage_code):
        sequence = self._get_sequence_record(stage_code)
        next_number = sequence.sudo().next_by_id()

        prefix = (company.sequence_prefix or '').strip().upper()
        if not prefix:
            prefix = (company.name or 'SO')[:2].upper()

        today = date.today()
        return (
            f"{prefix}/{today.strftime('%m')}/{today.strftime('%y')}"
            f"-{stage_code}{next_number}"
        )

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals_list = []

        for vals in vals_list:
            vals = dict(vals or {})

            incoming_name = vals.get('name')
            if isinstance(incoming_name, str):
                incoming_name = incoming_name.strip()

            # Keep any value coming from the import sheet.
            if incoming_name not in (None, False, '', '/', 'New'):
                prepared_vals_list.append(vals)
                continue

            company_id = vals.get('company_id') or self.env.company.id
            company = self.env['res.company'].sudo().browse(company_id)
            vals['name'] = self._build_custom_reference(company, 'Q')
            prepared_vals_list.append(vals)

        records = super().create(prepared_vals_list)

        # Final safety net.
        missing_name_orders = records.filtered(
            lambda order: not order.name
            or str(order.name).strip() in ('', '/', 'New')
        )
        for order in missing_name_orders:
            company = order.company_id.sudo() or self.env.company
            order.sudo().write({
                'name': order._build_custom_reference(company, 'Q'),
            })

        return records

    def action_confirm(self):
        quotation_names = {
            order.id: order.name
            for order in self
            if order.name and '-S' not in order.name
        }

        result = super().action_confirm()

        for order in self:
            if order.state != 'sale':
                continue

            quotation_name = quotation_names.get(order.id)
            values = {}

            if quotation_name and not order.quotation_reference:
                values['quotation_reference'] = quotation_name

            if not (order.name and '-S' in order.name):
                company = order.company_id.sudo()
                values['name'] = order._build_custom_reference(company, 'S')

            if values:
                order.sudo().write(values)

        return result
