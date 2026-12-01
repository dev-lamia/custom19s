from odoo import api, fields, models
from odoo.exceptions import UserError

APPROVAL_SUMMARY = 'Approve condition transfer'


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    condition_id = fields.Many2one(
        'stock.condition', string='Condition', tracking=True, copy=False, index='btree_not_null',
        help='Pick a condition: the destination (and operation type) is filled from the matching From → To rule.')
    allowed_condition_ids = fields.Many2many(
        'stock.condition', compute='_compute_allowed_condition_ids')
    condition_rule_id = fields.Many2one(
        'stock.condition.rule', string='Condition Rule', compute='_compute_condition_rule')
    condition_approval_required = fields.Boolean(compute='_compute_condition_rule')
    condition_approval_state = fields.Selection([
        ('none', 'Not Requested'),
        ('to_approve', 'Waiting Approval'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
    ], string='Condition Approval', default='none', copy=False, tracking=True)
    condition_approved_by_id = fields.Many2one('res.users', string='Approved By', readonly=True, copy=False)
    condition_approved_date = fields.Datetime(string='Approved On', readonly=True, copy=False)
    condition_can_approve = fields.Boolean(compute='_compute_condition_can_approve')

    @api.depends('location_id', 'company_id')
    def _compute_allowed_condition_ids(self):
        Rule = self.env['stock.condition.rule']
        for picking in self:
            picking.allowed_condition_ids = Rule._get_allowed_conditions(picking.location_id, picking.company_id)

    @api.depends('condition_id', 'location_id', 'company_id', 'move_ids.product_id', 'move_ids.location_id')
    def _compute_condition_rule(self):
        for picking in self:
            rules = picking._get_condition_rules()
            picking.condition_rule_id = rules[:1]
            picking.condition_approval_required = any(rules.mapped('need_approval'))

    @api.depends('condition_id', 'condition_approval_state')
    @api.depends_context('uid')
    def _compute_condition_can_approve(self):
        for picking in self:
            rules = picking._get_condition_rules().filtered('need_approval')
            picking.condition_can_approve = bool(rules) and rules._user_can_approve()

    # ------------------------------------------------------------------
    # Rule lookup
    # ------------------------------------------------------------------
    def _get_condition_rules(self):
        """All rules that apply to this transfer's moves (one per distinct match)."""
        self.ensure_one()
        Rule = self.env['stock.condition.rule']
        if not self.condition_id:
            return Rule
        moves = self.move_ids.filtered(lambda m: m.state != 'cancel' and m.product_id)
        if not moves:
            return Rule._get_rule(self.condition_id, self.env['product.product'], self.location_id, self.company_id)
        rules = Rule
        for move in moves:
            rules |= Rule._get_rule(self.condition_id, move.product_id, move.location_id or self.location_id, self.company_id)
        return rules

    @api.onchange('condition_id', 'location_id')
    def _onchange_condition_id(self):
        if not self.condition_id:
            return
        self.condition_approval_state = 'none'
        product = self.move_ids.filtered('product_id')[:1].product_id
        rule = self.env['stock.condition.rule']._get_rule(
            self.condition_id, product, self.location_id, self.company_id)
        if not rule:
            return {'warning': {
                'title': self.env._('No rule found'),
                'message': self.env._(
                    'There is no From → To rule for condition "%(condition)s" from %(location)s. '
                    'Ask your inventory manager to add one in Configuration > Condition Rules.',
                    condition=self.condition_id.name, location=self.location_id.display_name),
            }}
        source = self.location_id
        if rule.picking_type_id and rule.picking_type_id != self.picking_type_id:
            # changing the operation type recomputes the locations, so restore the source after
            self.picking_type_id = rule.picking_type_id
            self.location_id = source
        self.location_dest_id = rule.location_dest_id

    def write(self, vals):
        if 'condition_id' in vals and 'condition_approval_state' not in vals:
            changed = self.filtered(lambda p: p.condition_id.id != vals['condition_id'])
            if changed:
                super(StockPicking, changed).write({'condition_approval_state': 'none'})
        return super().write(vals)

    # ------------------------------------------------------------------
    # Approval
    # ------------------------------------------------------------------
    def action_condition_request_approval(self):
        for picking in self:
            rules = picking._get_condition_rules().filtered('need_approval')
            if not rules:
                raise UserError(self.env._('%s does not need approval.', picking.display_name))
            picking.condition_approval_state = 'to_approve'
            for user in rules._get_approver_users():
                picking.activity_schedule(
                    'mail.mail_activity_data_todo', user_id=user.id,
                    summary=APPROVAL_SUMMARY,
                    note=self.env._('Condition: %(condition)s, %(src)s → %(dest)s',
                                    condition=picking.condition_id.name,
                                    src=picking.location_id.display_name,
                                    dest=picking.location_dest_id.display_name))
            picking.message_post(body=self.env._('Approval requested for condition "%s".', picking.condition_id.name))
        return True

    def _condition_close_activities(self, feedback):
        activities = self.activity_ids.filtered(lambda a: a.summary == APPROVAL_SUMMARY)
        if activities:
            activities.action_feedback(feedback=feedback)

    def action_condition_approve(self):
        for picking in self:
            if picking.condition_approval_state != 'to_approve':
                raise UserError(self.env._('%s is not waiting for approval.', picking.display_name))
            rules = picking._get_condition_rules().filtered('need_approval')
            if not rules._user_can_approve():
                raise UserError(self.env._('You are not allowed to approve this transfer.'))
            picking.write({
                'condition_approval_state': 'approved',
                'condition_approved_by_id': self.env.user.id,
                'condition_approved_date': fields.Datetime.now(),
            })
            picking._condition_close_activities(self.env._('Approved'))
        return True

    def action_condition_refuse(self):
        for picking in self:
            rules = picking._get_condition_rules().filtered('need_approval')
            if not rules._user_can_approve():
                raise UserError(self.env._('You are not allowed to refuse this transfer.'))
            picking.condition_approval_state = 'refused'
            picking._condition_close_activities(self.env._('Refused'))
        return True

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def button_validate(self):
        # check early so the user gets the message before backorder / immediate wizards
        self.move_ids.filtered(lambda m: m.state not in ('done', 'cancel'))._check_condition_rules()
        return super().button_validate()
