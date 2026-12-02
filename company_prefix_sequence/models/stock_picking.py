from odoo import models, fields, api, _


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    is_purchase_receipt = fields.Boolean(
        string='Is Purchase Receipt',
        compute='_compute_is_purchase_receipt',
    )

    @api.depends('move_ids.purchase_line_id')
    def _compute_is_purchase_receipt(self):
        for picking in self:
            picking.is_purchase_receipt = any(
                picking.move_ids.mapped('purchase_line_id')
            )
