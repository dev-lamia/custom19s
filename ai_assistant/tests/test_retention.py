from datetime import datetime
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..models import audit_log


@tagged('post_install', '-at_install')
class TestCalendarYearRetention(TransactionCase):
    def test_dhaka_year_boundary(self):
        self.assertEqual(
            audit_log.audit_year_start_utc(datetime(2026, 12, 31, 17, 59, 59)),
            datetime(2025, 12, 31, 18),
        )
        self.assertEqual(
            audit_log.audit_year_start_utc(datetime(2026, 12, 31, 18)),
            datetime(2026, 12, 31, 18),
        )

    def test_cleanup_preserves_boundary_and_business_record(self):
        logs = self.env['global.audit.log'].sudo().with_context(
            _global_audit_internal=True, tracking_disable=True,
            mail_create_nolog=True, mail_create_nosubscribe=True,
        )
        partner = self.env['res.partner'].create({'name': 'Retention test'})
        values = {
            'model_name': 'res.partner', 'record_id': partner.id,
            'actor_name': 'Retention test', 'operation': 'write',
        }
        expired, boundary, current = logs.create([
            dict(values, event_date=datetime(2026, 12, 31, 17, 59, 59)),
            dict(values, event_date=datetime(2026, 12, 31, 18)),
            dict(values, event_date=datetime(2027, 1, 1, 1)),
        ])
        with patch.object(audit_log, 'audit_year_start_utc',
                          return_value=datetime(2026, 12, 31, 18)):
            logs._purge_previous_year_batch(limit=10000)
        self.assertFalse(expired.exists())
        self.assertTrue(boundary.exists())
        self.assertTrue(current.exists())
        self.assertTrue(partner.exists())
