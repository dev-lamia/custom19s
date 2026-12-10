from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestGlobalAudit(TransactionCase):
    def test_partner_archive(self):
        partner = self.env['res.partner'].create({'name': 'Audit Test Partner'})
        partner.write({'active': False})
        log = self.env['global.audit.log'].sudo().search([
            ('model_name', '=', 'res.partner'), ('record_id', '=', partner.id),
            ('operation', '=', 'archive'),
        ], limit=1)
        self.assertTrue(log)
        self.assertEqual(log.actor_id, self.env.user)

    def test_many2many_names_and_noop(self):
        partner = self.env['res.partner'].create({'name': 'Audit Relation Test'})
        tags = self.env['res.partner.category'].create([
            {'name': 'Audit Old Tag'}, {'name': 'Audit New Tag'},
        ])
        partner.write({'category_id': [(6, 0, tags[:1].ids)]})
        partner.write({'category_id': [(6, 0, tags[1:].ids)]})
        messages = partner.message_ids.filtered(
            lambda message: 'Audit Old Tag → Audit New Tag' in (message.body or '')
        )
        self.assertTrue(messages)
        count = len(partner.message_ids)
        partner.write({'category_id': [(6, 0, tags[1:].ids)]})
        self.assertEqual(len(partner.message_ids), count)

    def test_sensitive_field_filter(self):
        partner = self.env['res.partner']
        field = partner._fields['name']
        self.assertTrue(partner._global_audit_skip_field('access_token', field))
        self.assertTrue(partner._global_audit_skip_field('password', field))
        self.assertFalse(partner._global_audit_skip_field('name', field))

    def test_studio_route_resolution(self):
        """Odoo 17+ form URLs resolve to the record, Studio suffix included."""
        admin = self.env.ref('base.user_admin')
        partner = self.env['res.partner'].create({'name': 'Route Test Partner'})
        action = self.env['ir.actions.act_window'].create({
            'name': 'Route Test', 'res_model': 'res.partner', 'path': 'chatter-log-route-test',
        })
        resolve = self.env['res.partner']._global_audit_route_record
        for path in ('/odoo/res.partner/%s' % partner.id,
                     '/odoo/action-%s/%s' % (action.id, partner.id),
                     '/odoo/action-%s/%s/studio' % (action.id, partner.id),
                     '/odoo/chatter-log-route-test/%s' % partner.id,
                     '/odoo/action-base.action_partner_form/%s' % partner.id):
            self.assertEqual(resolve(path, '', admin), partner, path)
        self.assertEqual(resolve('/odoo/chatter-log-route-test', '', admin) or None, None)
        # A conflicting model hint must never route the note anywhere.
        self.assertFalse(resolve('/odoo/res.partner/%s' % partner.id, 'res.users', admin))
        self.assertEqual(resolve('/odoo/unknown-path/%s' % partner.id, 'res.partner', admin), partner)

    def test_studio_view_structure_notes(self):
        from ..models.view_diff import semantic_changes
        before = ("<data><xpath expr=\"//field[@name='email']\" position=\"after\">"
                  "<field name=\"x_ref\" string=\"Ref\"/></xpath></data>")
        after = before.replace('</data>', "<xpath expr=\"//field[@name='vat']\" position=\"replace\"/></data>")
        self.assertEqual(semantic_changes('', before, {'x_ref': 'Ref'}), [('Field Added', 'Ref')])
        self.assertEqual(semantic_changes(before, after, {'vat': 'Tax ID'}), [('Field Removed', 'Tax ID')])

    def test_product_cost_note(self):
        """Cost (internal-user group, non-stored on the template) reaches the chatter."""
        if 'product.template' not in self.env.registry.models:
            self.skipTest('product is not installed')
        Template = self.env['product.template']
        self.assertFalse(Template._global_audit_skip_field(
            'standard_price', Template._fields['standard_price'], explicit=True))
        template = Template.create({'name': 'Chatter Log Cost Test'})
        template.write({'standard_price': 50.0})
        template.write({'standard_price': 75.25})
        bodies = ' | '.join(template.message_ids.mapped('body'))
        self.assertIn('Cost: 0 → 50', bodies)
        self.assertIn('Cost: 50 → 75.25', bodies)
