from odoo import api, fields, models


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    rm_qc_inspect = fields.Boolean(
        string='RM QC Inspection',
        compute='_compute_rm_qc_inspect', store=True, readonly=False,
        help='RM QC (Quality Checks with readings, Pass / Fail) is done on transfers of '
             'this operation type. Passed quantities continue to the destination, failed '
             'quantities go to the Control Point\'s Failure Location. '
             'Default: Receipts. For "receive first, inspect later" untick it on Receipts '
             'and tick it on the next step (e.g. Storage).')

    @api.depends('code')
    def _compute_rm_qc_inspect(self):
        for picking_type in self:
            picking_type.rm_qc_inspect = picking_type.code == 'incoming'
