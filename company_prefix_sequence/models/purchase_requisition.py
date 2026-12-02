from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date


class PurchaseRequisition(models.Model):
    _inherit = 'tam.purchase.requisition'


    def _build_custom_reference(self, company):
        """
        Build: PREFIX/MM/YY-00001
        Uses our global ir.sequence (tam.purchase.requisition.global.yearly).
        """
        sequence = self.env.ref(
            'company_prefix_sequence.seq_tam_purchase_requisition_global_yearly',
            raise_if_not_found=False,
        )
        if not sequence:
            raise UserError(_(
                "Global purchase requisition sequence not found. Please upgrade/reinstall the module."
            ))

        next_number = sequence.sudo().next_by_id()

        prefix = (company.sequence_prefix or '').strip().upper()
        if not prefix:
            prefix = (company.name or 'PR')[:2].upper()

        today = date.today()
        return f"{prefix}/{today.strftime('%m')}/{today.strftime('%y')}-{next_number}"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name') in (False, '/', 'New') or not vals.get('name'):
                company_id = vals.get('company_id') or self.env.company.id
                company = self.env['res.company'].sudo().browse(company_id)
                vals['name'] = self._build_custom_reference(company)

        records = super().create(vals_list)

        for record in records:
            if not record.name or record.name in ('New', '/') or ('/' not in record.name and record.name.upper().startswith('PR')):
                record.sudo().write({'name': record._build_custom_reference(record.company_id or self.env.company)})

        return records
