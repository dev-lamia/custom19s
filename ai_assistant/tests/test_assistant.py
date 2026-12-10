from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAuditAssistant(TransactionCase):
    def test_domain_validation(self):
        service = self.env['chatter.audit.assistant']
        metadata = {'operation': {}, 'model_name': {}}
        self.assertEqual(service._domain([
            ['operation', '=', 'archive'], ['model_name', '=', 'sale.order'],
        ], metadata), ['&', ('operation', '=', 'archive'), ('model_name', '=', 'sale.order')])
        self.assertEqual(service._domain(['|', ['operation', '=', 'login'],
                                         ['operation', '=', 'logout']], metadata),
                         ['|', ('operation', '=', 'login'), ('operation', '=', 'logout')])
        for bad in ([['password', '=', 'x']], [['operation', 'child_of', 1]],
                    [['operation', '=', {'python': 'bad'}]], ['|', []]):
            with self.assertRaises(ValidationError):
                service._domain(bad, metadata)
