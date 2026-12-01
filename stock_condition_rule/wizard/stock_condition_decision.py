from collections import defaultdict

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class StockConditionDecision(models.TransientModel):
    _name = 'stock.condition.decision'
    _description = 'Condition Decision (e.g. Quarantine)'

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    location_id = fields.Many2one('stock.location', string='From', readonly=True)
    line_ids = fields.One2many('stock.condition.decision.line', 'wizard_id', string='Stock')
    allowed_condition_ids = fields.Many2many('stock.condition', compute='_compute_allowed_condition_ids')
    condition_id = fields.Many2one(
        'stock.condition', string='Decision', required=True,
        domain="[('id', 'in', allowed_condition_ids)]")
    rule_id = fields.Many2one('stock.condition.rule', compute='_compute_rule_id')
    location_dest_id = fields.Many2one(related='rule_id.location_dest_id', string='To')
    need_approval = fields.Boolean(related='rule_id.need_approval')
    is_return = fields.Boolean(compute='_compute_rule_id')
    partner_id = fields.Many2one('res.partner', string='Supplier')
    note = fields.Char(string='Reason')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_model') != 'stock.quant':
            return res
        quants = self.env['stock.quant'].browse(self.env.context.get('active_ids', [])).filtered(
            lambda q: q.quantity > 0)
        if not quants:
            raise UserError(self.env._('Select at least one stock line with a positive quantity.'))
        if len(quants.location_id) > 1:
            raise UserError(self.env._('Select stock from one location at a time.'))
        res['location_id'] = quants.location_id.id
        res['company_id'] = quants.company_id[:1].id or self.env.company.id
        res['line_ids'] = [Command.create({
            'quant_id': quant.id,
            'quantity': quant.quantity - quant.reserved_quantity,
        }) for quant in quants if quant.quantity - quant.reserved_quantity > 0]
        if not res['line_ids']:
            raise UserError(self.env._('All selected stock is already reserved in other transfers.'))
        return res

    @api.depends('location_id', 'company_id')
    def _compute_allowed_condition_ids(self):
        Rule = self.env['stock.condition.rule']
        for wizard in self:
            wizard.allowed_condition_ids = Rule._get_allowed_conditions(wizard.location_id, wizard.company_id)

    @api.depends('condition_id', 'location_id', 'line_ids.product_id')
    def _compute_rule_id(self):
        Rule = self.env['stock.condition.rule']
        for wizard in self:
            rule = Rule._get_rule(wizard.condition_id, wizard.line_ids[:1].product_id,
                                  wizard.location_id, wizard.company_id)
            wizard.rule_id = rule
            wizard.is_return = rule.location_dest_id.usage == 'supplier'

    def _get_picking_type(self, rule):
        picking_type = rule.picking_type_id or self.location_id.warehouse_id.int_type_id
        if not picking_type:
            raise UserError(self.env._('Set an Operation Type on rule "%s".', rule.name))
        return picking_type

    def action_confirm(self):
        self.ensure_one()
        Rule = self.env['stock.condition.rule']
        lines_by_rule = defaultdict(lambda: self.env['stock.condition.decision.line'])
        for line in self.line_ids.filtered(lambda l: l.quantity > 0):
            if line.quantity > line.available_quantity:
                raise UserError(self.env._(
                    'You can move at most %(qty)s of "%(product)s".',
                    qty=line.available_quantity, product=line.product_id.display_name))
            rule = Rule._get_rule(self.condition_id, line.product_id, self.location_id, self.company_id)
            if not rule:
                raise UserError(self.env._(
                    'No From → To rule for "%(condition)s" and product "%(product)s".',
                    condition=self.condition_id.name, product=line.product_id.display_name))
            lines_by_rule[rule] |= line
        if not lines_by_rule:
            raise UserError(self.env._('Nothing to move.'))

        pickings = self.env['stock.picking']
        for rule, lines in lines_by_rule.items():
            picking_type = self._get_picking_type(rule)
            moves = []
            for product, product_lines in lines.grouped('product_id').items():
                moves.append(Command.create({
                    'product_id': product.id,
                    'product_uom': product.uom_id.id,
                    'product_uom_qty': sum(product_lines.mapped('quantity')),
                    'location_id': self.location_id.id,
                    'location_dest_id': rule.location_dest_id.id,
                    'picking_type_id': picking_type.id,
                    'company_id': self.company_id.id,
                    'move_line_ids': [Command.create({
                        'quant_id': l.quant_id.id,
                        'product_id': product.id,
                        'product_uom_id': product.uom_id.id,
                        'quantity': l.quantity,
                        'location_id': l.quant_id.location_id.id,
                        'location_dest_id': rule.location_dest_id.id,
                    }) for l in product_lines],
                }))
            picking = self.env['stock.picking'].create({
                'picking_type_id': picking_type.id,
                'location_id': self.location_id.id,
                'location_dest_id': rule.location_dest_id.id,
                'partner_id': self.partner_id.id,
                'condition_id': self.condition_id.id,
                'origin': self.note or self.condition_id.name,
                'company_id': self.company_id.id,
                'move_ids': moves,
            })
            picking.action_confirm()
            if rule.need_approval:
                picking.action_condition_request_approval()
            pickings |= picking

        action = self.env['ir.actions.act_window']._for_xml_id('stock.action_picking_tree_all')
        if len(pickings) == 1:
            action.update({'res_id': pickings.id, 'views': [(False, 'form')], 'view_mode': 'form'})
        else:
            action['domain'] = [('id', 'in', pickings.ids)]
        return action


class StockConditionDecisionLine(models.TransientModel):
    _name = 'stock.condition.decision.line'
    _description = 'Condition Decision Line'

    wizard_id = fields.Many2one('stock.condition.decision', required=True, ondelete='cascade')
    quant_id = fields.Many2one('stock.quant', required=True, readonly=True)
    product_id = fields.Many2one(related='quant_id.product_id')
    lot_id = fields.Many2one(related='quant_id.lot_id')
    package_id = fields.Many2one(related='quant_id.package_id')
    product_uom_id = fields.Many2one(related='quant_id.product_uom_id')
    available_quantity = fields.Float(compute='_compute_available_quantity', digits='Product Unit')
    quantity = fields.Float(string='Quantity to Move', digits='Product Unit')

    @api.depends('quant_id')
    def _compute_available_quantity(self):
        for line in self:
            line.available_quantity = line.quant_id.quantity - line.quant_id.reserved_quantity
