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
