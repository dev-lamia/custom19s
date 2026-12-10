from unittest.mock import patch

from odoo.tests import TransactionCase, tagged
from odoo.tools.sql import table_columns

from ..models import audit_log


@tagged('post_install', '-at_install')
class TestAuditUpgradeGuard(TransactionCase):
    def test_missing_column_skips_audit_without_blocking_config_create(self):
        logs = self.env['global.audit.log'].sudo()
        columns = table_columns(self.env.cr, logs._table)
        self.assertTrue(audit_log.audit_storage_ready(self.env))
        columns.pop('affected_model')
        with patch.object(audit_log, 'table_columns', return_value=columns):
            self.assertFalse(audit_log.audit_storage_ready(self.env))
            parameter = self.env['ir.config_parameter'].sudo().create({
                'key': 'ai_assistant.test_upgrade_guard', 'value': 'test',
            })
            logs._record_activity('login')
        self.assertTrue(parameter.exists())
        self.assertFalse(logs.search_count([
            ('model_name', '=', 'ir.config_parameter'),
            ('record_id', '=', parameter.id),
        ]))
        self.assertTrue(audit_log.audit_storage_ready(self.env))
        partner = self.env['res.partner'].create({'name': 'Audit schema ready'})
        self.assertTrue(logs.search_count([
            ('model_name', '=', 'res.partner'),
            ('record_id', '=', partner.id), ('operation', '=', 'create'),
        ]))

    def test_missing_table_and_install_mode(self):
        with patch.object(audit_log, 'table_columns', return_value={}):
            self.assertFalse(audit_log.audit_storage_ready(self.env))
        self.assertFalse(audit_log.audit_storage_ready(
            self.env['res.partner'].with_context(install_mode=True).env
        ))
