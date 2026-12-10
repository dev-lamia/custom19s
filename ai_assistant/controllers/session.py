from odoo import http
from odoo.http import request
from odoo.addons.web.controllers.session import Session


class AuditSession(Session):
    def _audit_logout(self):
        if request.session.uid and request.db:
            request.env['global.audit.log'].with_user(request.session.uid)._record_activity('logout')

    @http.route(readonly=False)
    def logout(self, redirect='/odoo'):
        self._audit_logout()
        return super().logout(redirect=redirect)

    @http.route(readonly=False)
    def destroy(self):
        self._audit_logout()
        return super().destroy()
