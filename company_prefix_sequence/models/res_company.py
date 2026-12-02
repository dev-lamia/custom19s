from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    sequence_prefix = fields.Char(
        string='Document Prefix',
        size=5,
        help='Short prefix used in Sale/Purchase Order numbering.\n'
             'Examples: TG, TH, TA, TT\n'
             'Result format: TT/01/25-00001',
    )

    @api.constrains('sequence_prefix')
    def _check_sequence_prefix(self):
        for company in self:
            if company.sequence_prefix:
                prefix = company.sequence_prefix.strip().upper()
                if not prefix.isalnum():
                    raise ValidationError(
                        "Document Prefix must contain only letters/numbers (e.g. TG, TH, TA, TT)."
                    )
                duplicate = self.search([
                    ('sequence_prefix', '=ilike', prefix),
                    ('id', '!=', company.id),
                ])
                if duplicate:
                    raise ValidationError(
                        f"Prefix '{prefix}' is already used by '{duplicate[0].name}'. "
                        "Each company must have a unique prefix."
                    )

    @api.onchange('sequence_prefix')
    def _onchange_sequence_prefix(self):
        if self.sequence_prefix:
            self.sequence_prefix = self.sequence_prefix.upper().strip()

    def write(self, vals):
        res = super().write(vals)
        # When a new company is created/updated, archive its sale/purchase/pre-sale/purchase requisition sequences
        self._archive_company_order_sequences()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        # Archive sale/purchase/pre-sale/purchase requisition sequences for newly created companies
        companies._archive_company_order_sequences()
        return companies

    def _archive_company_order_sequences(self):
        """
        Archive the per-company sale.order, purchase.order, pre-sale review and purchase requisition sequences for this company.
        This ensures only our global sequences are used.
        """
        sequences = self.env['ir.sequence'].sudo().search([
            ('code', 'in', ['sale.order', 'purchase.order', 'presale.v2.approval.request', 'tam.purchase.requisition']),
            ('company_id', 'in', self.ids),
            ('active', '=', True),
        ])
        if sequences:
            sequences.write({'active': False})
