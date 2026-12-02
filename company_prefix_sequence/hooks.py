from odoo import SUPERUSER_ID, api


def _archive_sequences(env, code):
    sequences = env['ir.sequence'].sudo().search([
        ('code', '=', code),
        ('company_id', '!=', False),
    ])
    if sequences:
        sequences.write({'active': False})
        company_names = sequences.mapped('company_id.name')
        print(f"[company_prefix_sequence] Archived {len(sequences)} per-company {code} sequences: {company_names}")
    else:
        print(f"[company_prefix_sequence] No per-company {code} sequences found to archive.")


def post_init_hook(env):
    """Archive per-company sale.order, purchase.order, pre-sale and purchase requisition sequences."""
    _archive_sequences(env, 'sale.order')
    _archive_sequences(env, 'purchase.order')
    _archive_sequences(env, 'presale.v2.approval.request')
    _archive_sequences(env, 'tam.purchase.requisition')
