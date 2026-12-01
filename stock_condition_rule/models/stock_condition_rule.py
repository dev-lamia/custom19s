from odoo import api, fields, models
from odoo.exceptions import ValidationError


class StockConditionRule(models.Model):
    _name = 'stock.condition.rule'
    _description = 'Stock Condition Rule (From → To)'
    _order = 'sequence, id'
    _check_company_auto = True

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, index=True)
    condition_id = fields.Many2one('stock.condition', string='Condition', required=True, ondelete='restrict', index=True)
    product_categ_id = fields.Many2one(
        'product.category', string='Product Category',
        help='Leave empty to apply to all categories. Sub-categories are included.')
    product_id = fields.Many2one(
        'product.product', string='Product', check_company=True,
        help='Leave empty to apply to all products. A product rule wins over a category rule.')
    location_src_id = fields.Many2one(
        'stock.location', string='From', required=True, check_company=True,
        domain="[('usage', '=', 'internal')]",
        help='Source location. Its sub-locations are included.')
    location_dest_id = fields.Many2one(
        'stock.location', string='To', required=True, check_company=True,
        domain="[('usage', '!=', 'view')]",
        help='Destination location. Putaway into its sub-locations is allowed.')
    picking_type_id = fields.Many2one(
        'stock.picking.type', string='Operation Type', check_company=True,
        help="Operation type used for the transfer. Empty = the warehouse's internal transfer type.")
    need_approval = fields.Boolean(
        string='Needs Approval',
        help='The transfer cannot be validated until an approver approves it.')
    approver_group_id = fields.Many2one(
        'res.groups', string='Approver Group',
        default=lambda self: self.env.ref('stock_condition_rule.group_condition_approver', raise_if_not_found=False))
    note = fields.Text()

    @api.constrains('location_src_id', 'location_dest_id')
    def _check_locations(self):
        for rule in self:
            if rule.location_src_id == rule.location_dest_id:
                raise ValidationError(self.env._("'From' and 'To' must be different locations (rule: %s).", rule.name))

    # ------------------------------------------------------------------
    # Matching
    # ------------------------------------------------------------------
    def _matches(self, product, location_src):
        self.ensure_one()
        if not location_src or not location_src._child_of(self.location_src_id):
            return False
        if self.product_id and self.product_id != product:
            return False
        if self.product_categ_id:
            categ = product.categ_id if product else False
            if not categ or not categ.parent_path.startswith(self.product_categ_id.parent_path):
                return False
        return True

    @api.model
    def _get_rule(self, condition, product, location_src, company=None):
        """Return the most specific active rule for (condition, product, source location).
        Specificity: product rule > category rule > generic rule, then sequence."""
        if not condition or not location_src:
            return self.browse()
        company = company or self.env.company
        rules = self.search([
            ('condition_id', '=', condition.id),
            ('company_id', 'in', [company.id, False]),
        ])
        matched = rules.filtered(lambda r: r._matches(product, location_src))
        if not matched:
            return self.browse()
        return matched.sorted(lambda r: (
            0 if r.product_id else 1 if r.product_categ_id else 2,
            r.sequence, r.id))[:1]

    @api.model
    def _get_allowed_conditions(self, location_src, company=None):
        """Conditions that have at least one rule leaving from this location."""
        if not location_src:
            return self.env['stock.condition']
        company = company or self.env.company
        rules = self.search([('company_id', 'in', [company.id, False])])
        return rules.filtered(lambda r: location_src._child_of(r.location_src_id)).condition_id

    # ------------------------------------------------------------------
    # Approval helpers
    # ------------------------------------------------------------------
    def _get_approver_group(self):
        self.ensure_one()
        return self.approver_group_id or self.env.ref('stock.group_stock_manager')

    def _user_can_approve(self, user=None):
        user = user or self.env.user
        return all(rule._get_approver_group() in user.all_group_ids for rule in self)

    def _get_approver_users(self):
        users = self.env['res.users']
        for rule in self:
            users |= rule._get_approver_group().all_user_ids
        return users.filtered(lambda u: u.active and not u.share)
