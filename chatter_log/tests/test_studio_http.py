import json

from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestStudioChatterHttp(HttpCase):
    """Studio saves arrive as RPCs; the form header routes the note to the record."""

    def _rpc(self, model, method, args, headers=None):
        payload = {'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
            'model': model, 'method': method, 'args': args, 'kwargs': {}}}
        response = self.url_open('/web/dataset/call_kw/%s/%s' % (model, method),
                                 data=json.dumps(payload),
                                 headers={'Content-Type': 'application/json', **(headers or {})})
        self.assertNotIn('error', response.json(), response.text)

    def test_studio_view_and_menu_notes(self):
        partner = self.env['res.partner'].create({'name': 'Studio Chatter Partner'})
        base_form = self.env.ref('base.view_partner_form')
        view = self.env['ir.ui.view'].create({
            'name': 'Odoo Studio: res.partner.form customization', 'type': 'form',
            'model': 'res.partner', 'inherit_id': base_form.id, 'mode': 'extension',
            'arch': '<data><xpath expr="//field[@name=\'email\']" position="after">'
                    '<field name="ref"/></xpath></data>',
        })
        menu = self.env['ir.ui.menu'].create({'name': 'Chatter Log Menu'})
        self.authenticate('admin', 'admin')
        headers = {'X-Chatter-Form-Path': '/odoo/res.partner/%s' % partner.id,
                   'X-Chatter-Form-Model': 'res.partner'}
        arch = ('<data><xpath expr="//field[@name=\'email\']" position="after">'
                '<field name="ref"/></xpath>'
                '<xpath expr="//field[@name=\'email\']" position="attributes">'
                '<attribute name="string">E-mail address</attribute></xpath></data>')
        self._rpc('ir.ui.view', 'write', [[view.id], {'arch': arch}], headers)
        self._rpc('ir.ui.menu', 'write', [[menu.id], {'name': 'Chatter Log Renamed'}], headers)
        bodies = ' | '.join(partner.message_ids.mapped('body'))
        self.assertIn('Field Label Changed', bodies)
        self.assertIn('E-mail address', bodies)
        self.assertIn('Menu Label Changed', bodies)
        self.assertIn('Chatter Log Renamed', bodies)

        # Without the Studio header nothing is posted on the partner.
        count = len(partner.message_ids)
        self._rpc('ir.ui.menu', 'write', [[menu.id], {'name': 'Chatter Log Again'}])
        self.assertEqual(len(partner.message_ids), count)

    def test_backend_asset_bundle_builds(self):
        bundle = self.env['ir.qweb']._get_asset_bundle('web.assets_backend', debug_assets=True)
        raw = bundle.js().raw
        raw = raw.decode() if isinstance(raw, bytes) else raw
        self.assertIn('chatter_log_form_context', raw)
        self.assertIn('X-Chatter-Form-Path', raw)

    def test_browser_form_context_survives_studio_url(self):
        partner = self.env['res.partner'].create({'name': 'Browser Chatter Partner'})
        menu = self.env['ir.ui.menu'].create({'name': 'Browser Menu'})
        code = """
            (async () => {
                const wait = (ms) => new Promise((r) => setTimeout(r, ms));
                const ctx = JSON.parse(sessionStorage.getItem('chatter_log.form_context') || 'null');
                if (!ctx || ctx.path !== '/odoo/res.partner/%(pid)s' || ctx.model !== 'res.partner') {
                    console.error('form context not captured: ' + JSON.stringify(ctx));
                    return;
                }
                history.pushState({}, '', '/odoo/action-studio?mode=editor&_tab=views');
                await wait(200);
                const xhr = new XMLHttpRequest();
                xhr.open('POST', '/web/dataset/call_kw/ir.ui.menu/write');
                xhr.setRequestHeader('Content-Type', 'application/json');
                await new Promise((res) => {
                    xhr.onload = res;
                    xhr.send(JSON.stringify({jsonrpc: '2.0', method: 'call', id: 9, params: {
                        model: 'ir.ui.menu', method: 'write',
                        args: [[%(mid)s], {name: 'Renamed In Studio'}], kwargs: {}}}));
                });
                history.pushState({}, '', '/odoo/res.partner');
                await wait(200);
                if (sessionStorage.getItem('chatter_log.form_context')) {
                    console.error('context not cleared outside Studio');
                    return;
                }
                console.log('test successful');
            })();
        """ % {'pid': partner.id, 'mid': menu.id}
        self.browser_js('/odoo/res.partner/%s' % partner.id, code,
                        ready="!!document.querySelector('.o_form_view') && "
                              "!!sessionStorage.getItem('chatter_log.form_context')",
                        login='admin', timeout=120)
        bodies = ' | '.join(partner.message_ids.mapped('body'))
        self.assertIn('Renamed In Studio', bodies)
