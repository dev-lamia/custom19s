from odoo import api, fields, models


class StockLocation(models.Model):
    _inherit = 'stock.location'

    condition_controlled = fields.Boolean(
        string='Condition Controlled',
        help='Stock in this location (and its sub-locations) is on hold: it can only leave '
             'through a transfer that has a Condition with a matching From → To rule. '
             'Use it for Quarantine.')
    is_condition_controlled = fields.Boolean(
        string='Under Condition Control', compute='_compute_is_condition_controlled',
        store=True, recursive=True)

    @api.depends('condition_controlled', 'location_id.is_condition_controlled')
    def _compute_is_condition_controlled(self):
        for location in self:
            location.is_condition_controlled = (
                location.condition_controlled or location.location_id.is_condition_controlled)
