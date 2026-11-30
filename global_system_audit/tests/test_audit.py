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
