from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        result = super().session_info()
        result['ai_assistant_enabled'] = bool(
            result.get('uid') and
            self.env['chatter.audit.assistant']._can_use_assistant()
        )
        return result
