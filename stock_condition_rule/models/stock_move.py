from odoo import models
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _check_condition_rules(self):
        """Block any move that breaks the condition rules:
        * leaving a condition-controlled location without a condition,
        * no From → To rule for the condition,
        * destination not allowed by the rule,
        * rule needs approval and the transfer is not approved."""
        if self.env.context.get('skip_condition_rule_check'):
            return
        Rule = self.env['stock.condition.rule']
        for move in self:
            if move.state in ('done', 'cancel') or move.is_inventory:
                continue
            picking = move.picking_id
            condition = picking.condition_id
            if not condition:
                if move.location_id.is_condition_controlled:
                    raise UserError(self.env._(
                        '"%(product)s" is on hold in %(location)s. It can only leave through a transfer '
                        'with a Condition (use Operations > Condition Decision).',
                        product=move.product_id.display_name, location=move.location_id.display_name))
                continue
            rule = Rule._get_rule(condition, move.product_id, move.location_id, move.company_id)
            if not rule:
                raise UserError(self.env._(
                    'No From → To rule for condition "%(condition)s", product "%(product)s" from %(location)s.',
                    condition=condition.name, product=move.product_id.display_name,
                    location=move.location_id.display_name))
            destinations = move.move_line_ids.location_dest_id or move.location_dest_id
            wrong = destinations.filtered(lambda loc: not loc._child_of(rule.location_dest_id))
            if wrong:
                raise UserError(self.env._(
                    'Condition "%(condition)s" sends "%(product)s" to %(allowed)s, not to %(wrong)s.',
                    condition=condition.name, product=move.product_id.display_name,
                    allowed=rule.location_dest_id.display_name,
                    wrong=', '.join(wrong.mapped('display_name'))))
            if rule.need_approval and picking.condition_approval_state != 'approved':
                raise UserError(self.env._(
                    '%(picking)s needs approval (%(group)s) before it can be validated.',
                    picking=picking.display_name, group=rule._get_approver_group().name))

    def _action_done(self, cancel_backorder=False):
        self._check_condition_rules()
        return super()._action_done(cancel_backorder=cancel_backorder)
