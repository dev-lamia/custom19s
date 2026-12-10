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
        self.assertIn('ai_assistant_form_context', raw)
        self.assertIn('X-Chatter-Form-Path', raw)

    def test_browser_form_context_survives_studio_url(self):
        partner = self.env['res.partner'].create({'name': 'Browser Chatter Partner'})
        menu = self.env['ir.ui.menu'].create({'name': 'Browser Menu'})
        code = """
            (async () => {
                const wait = (ms) => new Promise((r) => setTimeout(r, ms));
                const ctx = JSON.parse(sessionStorage.getItem('ai_assistant.form_context') || 'null');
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
                if (sessionStorage.getItem('ai_assistant.form_context')) {
                    console.error('context not cleared outside Studio');
                    return;
                }
                console.log('test successful');
            })();
        """ % {'pid': partner.id, 'mid': menu.id}
        self.browser_js('/odoo/res.partner/%s' % partner.id, code,
                        ready="!!document.querySelector('.o_form_view') && "
                              "!!sessionStorage.getItem('ai_assistant.form_context')",
                        login='admin', timeout=120)
        bodies = ' | '.join(partner.message_ids.mapped('body'))
        self.assertIn('Renamed In Studio', bodies)

    def test_list_studio_change_goes_to_model_log(self):
        """Studio opened from a list: no record, so the note goes to the model log."""
        partner = self.env['res.partner'].create({'name': 'Untouched Partner'})
        view = self.env['ir.ui.view'].create({
            'name': 'Odoo Studio: res.partner.list customization', 'type': 'list',
            'model': 'res.partner', 'inherit_id': self.env.ref('base.view_partner_tree').id,
            'mode': 'extension', 'arch': '<data><xpath expr="//field[@name=\'email\']" '
                                         'position="after"><field name="ref"/></xpath></data>',
        })
        self.authenticate('admin', 'admin')
        arch = ('<data><xpath expr="//field[@name=\'email\']" position="after">'
                '<field name="ref"/><field name="website"/></xpath></data>')
        self._rpc('ir.ui.view', 'write', [[view.id], {'arch': arch}], {'X-Chatter-Studio': '1'})
        log = self.env['chatter.log.model'].search(
            [('model_id.model', '=', 'res.partner')])
        self.assertEqual(len(log), 1)
        bodies = ' | '.join(log.message_ids.mapped('body'))
        self.assertIn('Field Added', bodies)
        self.assertIn('List view of Contact', bodies)
        self.assertFalse(partner.message_ids.filtered(lambda m: 'Field Added' in (m.body or '')))
        self.assertRegex(bodies, r'By [^<]+ \(admin\) via Studio')

    def test_technical_changes_go_to_model_log(self):
        """Settings > Technical style changes (no Studio, no form) are logged per model."""
        admin = self.env.ref('base.user_admin')
        env = self.env(user=admin)
        model = env['ir.model']._get('res.partner')
        env['ir.model.fields'].create({
            'name': 'x_chatter_log_test', 'field_description': 'Chatter Log Test',
            'model_id': model.id, 'ttype': 'char',
        })
        env['ir.model.access'].create({
            'name': 'chatter log test access', 'model_id': model.id,
            'group_id': self.env.ref('base.group_user').id, 'perm_read': True,
        })
        menu = env['ir.ui.menu'].create({'name': 'Chatter Log Root Menu'})
        menu.write({'name': 'Chatter Log Root Renamed'})
        partner_log = self.env['chatter.log.model'].search([('model_id', '=', model.id)])
        bodies = ' | '.join(partner_log.message_ids.mapped('body'))
        self.assertIn('Chatter Log Test', bodies)
        self.assertIn('x_chatter_log_test', bodies)
        self.assertIn('chatter log test access', bodies)
        general = self.env['chatter.log.model'].search([('model_id', '=', False)])
        self.assertIn('Chatter Log Root Renamed', ' | '.join(general.message_ids.mapped('body')))
        action = env['chatter.log.model'].action_open_for_model('res.partner')
        self.assertEqual(action['res_id'], partner_log.id)

    def test_browser_gear_menu_opens_log(self):
        self.env['chatter.log.model']._get_for_model('res.partner')
        code = """
            (async () => {
                const wait = (ms) => new Promise((r) => setTimeout(r, ms));
                const until = async (sel) => {
                    for (let i = 0; i < 100; i++) {
                        const el = document.querySelector(sel);
                        if (el) { return el; }
                        await wait(100);
                    }
                    throw new Error('not found: ' + sel);
                };
                try {
                    (await until('.o_cp_action_menus button, .o_cp_action_menus .dropdown-toggle')).click();
                    (await until('.o_chatter_log_customization_menu')).click();
                    await until('.o_form_view .o-mail-Chatter, .o_form_view .o-mail-Form-chatter');
                    const title = document.querySelector('.o_form_view h1')?.textContent || '';
                    if (!title.includes('Contact')) { throw new Error('wrong log: ' + title); }
                    console.log('test successful');
                } catch (e) {
                    console.error(String(e));
                }
            })();
        """
        self.browser_js('/odoo/action-base.action_partner_form', code, ready="!!document.querySelector('.o_list_view, .o_kanban_view')",
                        login='admin', timeout=120)

    def test_report_change_shows_report_name_and_code(self):
        """Studio report edit: report name, previous/new code and attachments in the log."""
        admin = self.env.ref('base.user_admin')
        env = self.env(user=admin)
        template = env.ref('base.report_irmodeloverview')
        arch = ('<data><xpath expr="//u/strong[text()=\'Security\']" position="replace">'
                '<strong>%s</strong></xpath></data>')
        view = env['ir.ui.view'].create({
            'name': 'Odoo Studio: report_irmodeloverview customization', 'type': 'qweb',
            'inherit_id': template.id, 'mode': 'extension', 'arch': arch % 'Access Rights',
        })
        view.write({'arch': arch % 'Permissions'})
        log = self.env['chatter.log.model'].search([('model_id.model', '=', 'ir.model')])
        self.assertTrue(log)
        message = log.message_ids.sorted('id')[-1]
        body = message.body
        self.assertIn('Report:', body)
        self.assertIn('Model Overview', body)
        self.assertIn('(base.report_irmodeloverview)', body)
        self.assertNotIn('gen_key.', body)
        self.assertIn('Report Label Changed', body)
        self.assertIn('#e6ffec', body)   # green added line
        self.assertIn('#ffebe9', body)   # red removed line
        self.assertIn('Access Rights', body)
        self.assertIn('Permissions', body)
        names = message.attachment_ids.mapped('name')
        self.assertTrue(any(name.startswith('previous_') for name in names), names)
        self.assertTrue(any(name.startswith('new_') for name in names), names)
        new_file = message.attachment_ids.filtered(
            lambda a: a.name.startswith('new_') and a.name.endswith('report_template.xml'))
        self.assertIn(b'Permissions', new_file.raw)

    def test_server_action_code_diff(self):
        admin = self.env.ref('base.user_admin')
        env = self.env(user=admin)
        action = env['ir.actions.server'].create({
            'name': 'Chatter Log Code Test', 'model_id': env['ir.model']._get('res.partner').id,
            'state': 'code', 'code': 'records.write({"comment": "a"})',
        })
        action.write({'code': 'records.write({"comment": "b"})'})
        log = self.env['chatter.log.model'].search([('model_id.model', '=', 'res.partner')])
        body = log.message_ids.sorted('id')[-1].body
        text = body.replace('&#34;', '"').replace('&quot;', '"')
        self.assertIn('Python Code', text)
        self.assertRegex(text, r'#ffebe9[^>]*>.*?- records\.write\(\{"comment": "a"\}\)')
        self.assertRegex(text, r'#e6ffec[^>]*>.*?\+ records\.write\(\{"comment": "b"\}\)')

    def test_view_saved_without_change_posts_nothing(self):
        """Re-saving identical XML (Studio, modules) must not create vague notes."""
        admin = self.env.ref('base.user_admin')
        env = self.env(user=admin)
        view = env['ir.ui.view'].create({
            'name': 'chatter log same arch', 'type': 'list', 'model': 'res.partner',
            'inherit_id': self.env.ref('base.view_partner_tree').id, 'mode': 'extension',
            'arch': '<data><xpath expr="//field[@name=\'email\']" position="after">'
                    '<field name="ref"/></xpath></data>',
        })
        log = self.env['chatter.log.model'].search([('model_id.model', '=', 'res.partner')])
        count = len(log.message_ids)
        view.write({'arch': view.arch_db})
        view.write({'arch_updated': True})
        log.invalidate_recordset()
        self.assertEqual(len(log.message_ids), count)
        view.write({'priority': 99})
        log.invalidate_recordset()
        body = log.message_ids.sorted('id')[-1].body
        self.assertIn('16 → 99', body)
        self.assertIn('via server code', body)

    def test_studio_report_copy_named_once(self):
        """Studio copies report templates: the report is still named and the code shown once."""
        admin = self.env.ref('base.user_admin')
        env = self.env(user=admin)
        source = env.ref('base.report_irmodeloverview')
        document = env['ir.ui.view'].create({
            'name': 'report_irmodeloverview copy(1)', 'type': 'qweb',
            'key': 'studio_customization.report_irmodel_doc_copy', 'arch': source.arch_db,
        })
        env['ir.ui.view'].create({
            'name': 'studio main copy', 'type': 'qweb', 'key': 'studio_customization.report_irmodel_main',
            'arch': '<t t-name="studio_customization.report_irmodel_main">'
                    '<t t-call="studio_customization.report_irmodel_doc_copy"/></t>',
        })
        env['ir.actions.report'].create({
            'name': 'Model Overview copy(1)', 'model': 'ir.model', 'report_type': 'qweb-pdf',
            'report_name': 'studio_customization.report_irmodel_main',
        })
        document.write({'arch': document.arch_db.replace('Security', 'Securityyyy')})
        log = self.env['chatter.log.model'].search([('model_id.model', '=', 'ir.model')])
        message = log.message_ids.sorted('id')[-1]
        self.assertIn('Model Overview copy(1)', message.body)
        self.assertIn('studio_customization.report_irmodel_main', message.body)
        self.assertEqual(message.body.count('<strong>Code</strong>'), 1, message.body)
        self.assertEqual(len(message.attachment_ids), 2, message.attachment_ids.mapped('name'))
