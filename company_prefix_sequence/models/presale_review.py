from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date


class PresaleApprovalRequest(models.Model):
    _inherit = 'presale.v2.approval.request'


    def _build_custom_reference(self, company):
        """
        Build: PREFIX/MM/YY-00001
        Uses our global ir.sequence (presale.v2.approval.request.global.yearly).
        """
        sequence = self.env.ref(
            'company_prefix_sequence.seq_presale_review_global_yearly',
            raise_if_not_found=False,
        )
        if not sequence:
            raise UserError(_(
                'Global pre-sale review sequence not found. Please upgrade/reinstall the module.'
            ))

        next_number = sequence.sudo().next_by_id()

        prefix = (company.sequence_prefix or '').strip().upper()
        if not prefix:
            prefix = (company.name or 'PR')[:2].upper()

        today = date.today()
        return f"{prefix}/{today.strftime('%m')}/{today.strftime('%y')}-{next_number}"

    @api.model_create_multi
    def create(self, vals_list):
        """
        Set the custom reference before super() so the original module
        does not keep the default 'New' or override with another sequence.
        """
        for vals in vals_list:
            if vals.get('name') in (False, '/', 'New') or not vals.get('name'):
                company_id = vals.get('company_id') or self.env.company.id
                company = self.env['res.company'].sudo().browse(company_id)
                vals['name'] = self._build_custom_reference(company)

        return super().create(vals_list)
