from odoo import api, fields, models


class StockCondition(models.Model):
    _name = 'stock.condition'
    _description = 'Stock Condition'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char()
    sequence = fields.Integer(default=10)
    color = fields.Integer()
    description = fields.Text()
    active = fields.Boolean(default=True)
    rule_ids = fields.One2many('stock.condition.rule', 'condition_id', string='Rules')
    rule_count = fields.Integer(compute='_compute_rule_count')

    @api.depends('rule_ids')
    def _compute_rule_count(self):
        for condition in self:
            condition.rule_count = len(condition.rule_ids)

    def action_open_rules(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('stock_condition_rule.action_stock_condition_rule')
        action['domain'] = [('condition_id', '=', self.id)]
        action['context'] = {'default_condition_id': self.id}
        return action
