from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestConditionRule(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.wh = cls.env['stock.warehouse'].search([('company_id', '=', cls.env.company.id)], limit=1)
        cls.stock = cls.wh.lot_stock_id
        Location = cls.env['stock.location']
        cls.quarantine = Location.create({
            'name': 'Quarantine', 'location_id': cls.wh.view_location_id.id,
            'usage': 'internal', 'condition_controlled': True})
        cls.quarantine_bin = Location.create({
            'name': 'Q-Bin 1', 'location_id': cls.quarantine.id, 'usage': 'internal'})
        cls.rejection = Location.create({
            'name': 'WH-REJ', 'location_id': cls.wh.view_location_id.id, 'usage': 'internal'})
        cls.product = cls.env['product.product'].create({'name': 'Resin', 'is_storable': True})
        cls.released = cls.env.ref('stock_condition_rule.condition_released')
        cls.rejected = cls.env.ref('stock_condition_rule.condition_rejected')
        Rule = cls.env['stock.condition.rule']
        cls.rule_use = Rule.create({
            'name': 'Quarantine → Stock', 'condition_id': cls.released.id,
            'location_src_id': cls.quarantine.id, 'location_dest_id': cls.stock.id})
        cls.rule_reject = Rule.create({
            'name': 'Quarantine → WH-REJ', 'condition_id': cls.rejected.id,
            'location_src_id': cls.quarantine.id, 'location_dest_id': cls.rejection.id,
            'need_approval': True})
        cls.env['stock.quant']._update_available_quantity(cls.product, cls.quarantine_bin, 10)

    def _decide(self, condition, qty=None):
        quants = self.env['stock.quant'].search([
            ('product_id', '=', self.product.id), ('location_id', '=', self.quarantine_bin.id)])
        ctx = {'active_model': 'stock.quant', 'active_ids': quants.ids}
        with Form(self.env['stock.condition.decision'].with_context(**ctx)) as wiz_form:
            wiz_form.condition_id = condition
            if qty is not None:
                with wiz_form.line_ids.edit(0) as line:
                    line.quantity = qty
        wizard = wiz_form.save()
        action = wizard.action_confirm()
        return self.env['stock.picking'].browse(action['res_id'])

    def _qty(self, location):
        return self.env['stock.quant']._get_available_quantity(self.product, location)

    def test_01_allowed_conditions(self):
        allowed = self.env['stock.condition.rule']._get_allowed_conditions(self.quarantine_bin)
        self.assertEqual(allowed, self.released | self.rejected)
        self.assertTrue(self.quarantine_bin.is_condition_controlled)
        self.assertFalse(self.stock.is_condition_controlled)

    def test_02_blocked_without_condition(self):
        picking = self.env['stock.picking'].create({
            'picking_type_id': self.wh.int_type_id.id,
            'location_id': self.quarantine_bin.id,
            'location_dest_id': self.stock.id,
            'move_ids': [(0, 0, {
                'product_id': self.product.id, 'product_uom_qty': 5,
                'product_uom': self.product.uom_id.id,
                'location_id': self.quarantine_bin.id, 'location_dest_id': self.stock.id})],
        })
        picking.action_confirm()
        picking.action_assign()
        with self.assertRaises(UserError):
            picking.button_validate()

    def test_03_use_it(self):
        picking = self._decide(self.released, qty=4)
        self.assertEqual(picking.location_dest_id, self.stock)
        self.assertEqual(picking.condition_id, self.released)
        self.assertEqual(picking.state, 'assigned')
        picking.button_validate()
        self.assertEqual(picking.state, 'done')
        self.assertEqual(self._qty(self.stock), 4)
        self.assertEqual(self._qty(self.quarantine_bin), 6)

    def test_04_reject_needs_approval(self):
        picking = self._decide(self.rejected)
        self.assertEqual(picking.location_dest_id, self.rejection)
        self.assertEqual(picking.condition_approval_state, 'to_approve')
        with self.assertRaises(UserError):
            picking.button_validate()
        picking.action_condition_approve()
        self.assertEqual(picking.condition_approval_state, 'approved')
        picking.button_validate()
        self.assertEqual(picking.state, 'done')
        self.assertEqual(self._qty(self.rejection), 10)

    def test_05_wrong_destination(self):
        picking = self._decide(self.released, qty=2)
        picking.location_dest_id = self.rejection
        picking.move_ids.location_dest_id = self.rejection
        picking.move_line_ids.location_dest_id = self.rejection
        with self.assertRaises(UserError):
            picking.button_validate()

    def test_06_onchange_fills_destination(self):
        self.env.user.group_ids += self.env.ref('stock.group_stock_multi_locations')
        with Form(self.env['stock.picking']) as picking_form:
            picking_form.picking_type_id = self.wh.int_type_id
            picking_form.location_id = self.quarantine_bin
            picking_form.condition_id = self.released
            self.assertEqual(picking_form.location_dest_id, self.stock)
            with picking_form.move_ids.new() as move:
                move.product_id = self.product
                move.product_uom_qty = 1
        picking = picking_form.save()
        self.assertEqual(picking.location_dest_id, self.stock)
        self.assertEqual(picking.condition_rule_id, self.rule_use)
