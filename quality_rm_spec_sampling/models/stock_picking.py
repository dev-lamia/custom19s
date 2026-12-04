from odoo import Command, api, models, fields, _
from odoo.exceptions import UserError

# System parameter: set to 0 to allow validating receipts whose RM QC is not
# finished yet. A failed lot goes to the Control Point's Failure Location.
REQUIRE_QC_PARAM = 'quality_rm_spec_sampling.validate_requires_qc_pass'


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    rm_qc_check_ids = fields.One2many('quality.check', 'picking_id', string='Quality Checks')
    rm_qc_state = fields.Selection([
        ('none', 'No RM QC'),
        ('no_lot', 'Lot No. Missing'),
        ('pending', 'QC Pending'),
        ('in_progress', 'QC In Progress'),
        ('fail', 'QC Failed'),
        ('pass', 'QC Passed'),
    ], string='RM QC Status', compute='_compute_rm_qc_state', store=True, index=True,
        default='none')

    rm_qc_pass_count = fields.Integer(string='QC Pass', compute='_compute_rm_qc_counts')
    rm_qc_oos_count = fields.Integer(string='QC Out of Spec', compute='_compute_rm_qc_counts')
    rm_qc_fail_count = fields.Integer(string='QC Fail', compute='_compute_rm_qc_counts')
    rm_qc_pending_count = fields.Integer(string='QC Pending', compute='_compute_rm_qc_counts')

    @api.depends('rm_qc_check_ids.rm_qc_pass_count', 'rm_qc_check_ids.rm_qc_oos_count',
                 'rm_qc_check_ids.rm_qc_fail_count', 'rm_qc_check_ids.rm_qc_pending_count')
    def _compute_rm_qc_counts(self):
        for picking in self:
            checks = picking.rm_qc_check_ids.filtered('rm_qc_specification_id')
            picking.rm_qc_pass_count = sum(checks.mapped('rm_qc_pass_count'))
            picking.rm_qc_oos_count = sum(checks.mapped('rm_qc_oos_count'))
            picking.rm_qc_fail_count = sum(checks.mapped('rm_qc_fail_count'))
            picking.rm_qc_pending_count = sum(checks.mapped('rm_qc_pending_count'))

    # ------------------------------------------------------------------
    # What needs inspecting on this receipt
    # ------------------------------------------------------------------
    def _rm_qc_expected_rows(self):
        """[(product, lot_name)] for QC-required products still on the receipt.

        Lots are identified by name so lots typed on a not-yet-validated
        receipt (move line ``lot_name``) are treated the same as real lots.
        """
        self.ensure_one()
        rows = []
        for move in self.move_ids.filtered(
                lambda m: m.state != 'cancel' and m.product_id.rm_qc_required):
            lines = move.move_line_ids.filtered(lambda ml: ml.quantity > 0) or move.move_line_ids
            named = lines.filtered(lambda ml: ml.lot_id or ml.lot_name)
            if named:
                rows.extend((move.product_id, ml.lot_id.name or ml.lot_name) for ml in named)
            elif move.product_uom_qty or lines:
                rows.append((move.product_id, ''))
        seen, unique = set(), []
        for product, lot_name in rows:
            key = (product.id, lot_name or '')
            if key not in seen:
                seen.add(key)
                unique.append((product, lot_name or ''))
        return unique

    def _rm_qc_checks_by_key(self):
        """{(product_id, lot_name): quality.check} for RM incoming inspections."""
        self.ensure_one()
        result = {}
        checks = self.rm_qc_check_ids.filtered(
            lambda c: c.rm_qc_specification_id and c.rm_qc_scope == 'incoming')
        for check in checks.sorted('id'):
            names = check.lot_ids.mapped('name') or ['']
            for name in names:
                result.setdefault((check.product_id.id, name), check)
        return result

    def _rm_qc_relevant_checks(self):
        """RM checks that still match a product/lot present on the receipt."""
        self.ensure_one()
        by_key = self._rm_qc_checks_by_key()
        checks = self.env['quality.check']
        for product, lot_name in self._rm_qc_expected_rows():
            check = by_key.get((product.id, lot_name))
            if check:
                checks |= check
        return checks

    @api.depends('picking_type_id.rm_qc_inspect', 'state',
                 'move_ids.state', 'move_ids.product_id.rm_qc_required',
                 'move_ids.move_line_ids.lot_id', 'move_ids.move_line_ids.lot_name',
                 'move_ids.move_line_ids.quantity',
                 'rm_qc_check_ids.quality_state', 'rm_qc_check_ids.lot_ids',
                 'rm_qc_check_ids.rm_qc_specification_id')
    def _compute_rm_qc_state(self):
        for picking in self:
            if not picking.picking_type_id.rm_qc_inspect or picking.state == 'cancel':
                picking.rm_qc_state = 'none'
                continue
            rows = picking._rm_qc_expected_rows()
            if not rows:
                picking.rm_qc_state = 'none'
                continue
            by_key = picking._rm_qc_checks_by_key()
            checks = [by_key.get((product.id, lot_name)) for product, lot_name in rows]
            if any(check and check.quality_state == 'fail' for check in checks):
                picking.rm_qc_state = 'fail'
            elif any(not lot_name for _product, lot_name in rows):
                picking.rm_qc_state = 'no_lot'
            elif not all(checks):
                picking.rm_qc_state = 'pending'
            elif all(check.quality_state == 'pass' for check in checks):
                picking.rm_qc_state = 'pass'
            else:
                picking.rm_qc_state = 'in_progress'

    # ------------------------------------------------------------------
    # Create inspections
    # ------------------------------------------------------------------
    def _rm_qc_assign_typed_lots(self):
        """Turn lot numbers typed on the receipt (lot_name) into real lots.

        Odoo normally creates them only at validation; the inspection must be
        batch-wise before that, so create/reuse the same lot record now.
        Validation later uses the assigned lot instead of creating a second one.
        """
        Lot = self.env['stock.lot'].sudo()
        for picking in self:
            lines = picking.move_line_ids.filtered(
                lambda ml: ml.lot_name and not ml.lot_id
                and ml.product_id.rm_qc_required
                and ml.product_id.tracking != 'none')
            for line in lines:
                company = line.company_id or picking.company_id
                lot = Lot.search([
                    ('name', '=', line.lot_name),
                    ('product_id', '=', line.product_id.id),
                    ('company_id', 'in', [company.id, False]),
                ], limit=1)
                if not lot:
                    lot = Lot.create({
                        'name': line.lot_name,
                        'product_id': line.product_id.id,
                        'company_id': company.id,
                    })
                line.sudo().lot_id = lot

    def _rm_qc_ensure_checks(self):
        """Create (or reuse) one RM inspection per receipt x product x lot.

        Never modifies stock quantities and never replaces recorded results.
        """
        QualityCheck = self.env['quality.check']
        test_type = self.env['quality.point.test_type'].search(
            [('technical_name', '=', 'passfail')], limit=1)
        if not test_type:
            raise UserError(_('The standard Pass - Fail Quality test type is missing.'))
        Specification = self.env['rm.qc.specification']
        for picking in self:
            if not picking.picking_type_id.rm_qc_inspect:
                raise UserError(_(
                    'RM QC is not done on "%s". Tick "RM QC Inspection" on the operation '
                    'type where QC happens (Inventory > Configuration > Operation Types).')
                    % picking.picking_type_id.display_name)
            picking._rm_qc_assign_typed_lots()
            rows, missing = [], []
            untracked = picking.move_ids.filtered(
                lambda m: m.state != 'cancel' and m.product_id.rm_qc_required
                and m.product_id.tracking == 'none').product_id
            if untracked:
                raise UserError(_(
                    'Set Tracking = "By Lots" on %s. QC-required raw material is received '
                    'and inspected batch-wise.') % ', '.join(untracked.mapped('display_name')))
            for move in picking.move_ids.filtered(
                    lambda m: m.state != 'cancel' and m.product_id.rm_qc_required):
                lines = move.move_line_ids.filtered(lambda ml: ml.quantity > 0) or move.move_line_ids
                if not lines or any(not ml.lot_id for ml in lines):
                    missing.append(move.product_id.display_name)
                rows.extend((move.product_id, ml.lot_id) for ml in lines if ml.lot_id)
            if missing:
                raise UserError(_(
                    'Receipt %(receipt)s: enter the Lot / Batch number for %(products)s '
                    'first. RM QC is done batch-wise.'
                ) % {'receipt': picking.name, 'products': ', '.join(sorted(set(missing)))})
            seen = set()
            for product, lot in rows:
                key = (product.id, lot.id if lot else False)
                if key in seen:
                    continue
                seen.add(key)
                spec = Specification.with_company(picking.company_id)._find_approved(product)
                if not spec:
                    raise UserError(_('Active QC Standard missing for %s.')
                                    % product.display_name)

                self.env.flush_all()  # lots just assigned above must be visible
                lot_domain = (['|', ('lot_ids', 'in', [lot.id]), ('move_line_id.lot_id', '=', lot.id)]
                              if lot else [('lot_ids', '=', False)])
                existing_checks = QualityCheck.search([
                    ('picking_id', '=', picking.id),
                    ('product_id', '=', product.id),
                ] + lot_domain, order='id asc')
                if not existing_checks and lot:
                    # An inspection started before the batch number was known:
                    # attach it to this batch instead of creating a duplicate.
                    lotless = QualityCheck.search([
                        ('picking_id', '=', picking.id),
                        ('product_id', '=', product.id),
                        ('lot_ids', '=', False),
                        ('rm_qc_specification_id', '!=', False),
                        ('quality_state', '=', 'none'),
                    ], order='id asc', limit=1)
                    if lotless:
                        lotless.write({'lot_ids': [fields.Command.set([lot.id])]})
                        continue
                if existing_checks:
                    rm_checks = existing_checks.filtered('rm_qc_specification_id')
                    if rm_checks:
                        continue
                    editable = existing_checks.filtered(
                        lambda check: check.quality_state not in ('pass', 'fail')
                        and not check.rm_qc_parameter_line_ids)
                    if editable:
                        check = editable[0]
                        check.write({
                            'rm_qc_scope': 'incoming',
                            'rm_qc_specification_id': spec.id,
                        })
                        check.action_rm_qc_load_specification()
                    else:
                        raise UserError(_(
                            'A completed Quality Check already exists for %(product)s '
                            'on receipt %(receipt)s. A second QC was not created. '
                            'Review the existing check before entering RM samples.'
                        ) % {
                            'product': product.display_name,
                            'receipt': picking.name,
                        })
                    continue

                check = QualityCheck.create({
                    'title': _('RM Incoming QC: %s') % product.display_name,
                    'product_id': product.id, 'picking_id': picking.id,
                    'lot_ids': [fields.Command.set([lot.id])] if lot else [],
                    'test_type_id': test_type.id,
                    'measure_on': 'product',
                    'rm_qc_scope': 'incoming',
                    'rm_qc_specification_id': spec.id,
                    'company_id': picking.company_id.id,
                })
                check.action_rm_qc_load_specification()
        return True

    def _rm_qc_checks_action(self, title=None):
        return {
            'type': 'ir.actions.act_window',
            'name': title or _('Incoming RM Quality Checks'),
            'res_model': 'quality.check',
            'view_mode': 'list,form',
            'views': [
                (self.env.ref('quality_rm_spec_sampling.view_rm_qc_quality_check_list').id, 'list'),
                (self.env.ref('quality_control.quality_check_view_form').id, 'form'),
            ],
            'domain': [('picking_id', 'in', self.ids), ('rm_qc_specification_id', '!=', False)],
            'context': {'default_rm_qc_scope': 'incoming'},
        }

    def _rm_qc_needs_inspection(self):
        """True while a QC-required product of this receipt has no finished
        RM inspection (Pass / Fail) yet."""
        self.ensure_one()
        if not self.picking_type_id.rm_qc_inspect:
            return False
        rows = self._rm_qc_expected_rows()
        if not rows:
            return False
        checks = self._rm_qc_relevant_checks()
        return len(checks) < len(rows) or any(
            c.quality_state not in ('pass', 'fail') for c in checks)

    def check_quality(self):
        """Odoo's "Quality Checks" button: for QC-required products it opens
        the RM inspection (readings + Pass / Fail) instead of the popup."""
        to_inspect = self.filtered(lambda p: p._rm_qc_needs_inspection())
        if to_inspect:
            return to_inspect[:1].action_rm_qc_create_checks()
        return super().check_quality()

    def action_rm_qc_create_checks(self):
        """QC Inspection button: works on any receipt, including Done ones."""
        self._rm_qc_ensure_checks()
        return self._rm_qc_checks_action()

    # ------------------------------------------------------------------
    # Validation gate
    # ------------------------------------------------------------------
    def _rm_qc_native_siblings(self, check):
        """Odoo's own (Control Point) checks of this receipt for the same
        product and lot as an RM inspection."""
        self.ensure_one()
        lots = check.lot_ids
        siblings = self.rm_qc_check_ids.filtered(
            lambda c: c != check and not c.rm_qc_specification_id
            and c.product_id == check.product_id)
        if lots:
            siblings = siblings.filtered(
                lambda c: (c.lot_ids & lots) or (c.move_line_id.lot_id & lots)
                or (c.move_line_id.lot_name in lots.mapped('name')))
        return siblings

    def _rm_qc_failure_point(self, check):
        """Control Point whose Failure Locations apply to an RM inspection:
        its own, else the one of Odoo's check for the same lot, else an
        active Control Point of this operation covering the product."""
        self.ensure_one()
        point = check.point_id or self._rm_qc_native_siblings(check).point_id[:1]
        if point:
            return point
        product = check.product_id
        points = self.env['quality.point'].search([
            ('picking_type_ids', 'in', self.picking_type_id.ids),
            ('failure_location_ids', '!=', False),
        ])
        return points.filtered(
            lambda p: (not p.product_ids and not p.product_category_ids)
            or product in p.product_ids
            or (p.product_category_ids and product.categ_id.parent_path.startswith(
                tuple(p.product_category_ids.mapped('parent_path')))))[:1]

    def _rm_qc_sync_native_checks(self, check):
        """The RM inspection is the decision for its lot: give Odoo's own
        check for the same lot the same result, so no second popup asks."""
        self.ensure_one()
        siblings = self._rm_qc_native_siblings(check).filtered(
            lambda c: c.quality_state == 'none')
        if siblings and check.quality_state in ('pass', 'fail'):
            values = {'quality_state': check.quality_state}
            if check.quality_state == 'fail' and check.failure_location_id:
                values['failure_location_id'] = check.failure_location_id.id
            siblings.sudo().write(values)
        return True

    def _rm_qc_send_failed_to_failure_location(self, check):
        """Send the failed lot of an RM inspection to the Failure Location of
        its Control Point (first one), like Odoo's own Fail popup does.
        Returns False when no Failure Location is configured."""
        self.ensure_one()
        location = (check.failure_location_id
                    or self._rm_qc_failure_point(check).failure_location_ids[:1])
        if not location:
            return False
        if check.move_line_id and check.failure_location_id:
            # Odoo's own Fail popup already split off the failed quantity
            # and sent it to the Failure Location: nothing more to move.
            return True
        lot_names = set(check.lot_ids.mapped('name'))
        if check.move_line_id and check.move_line_id.picking_id == self:
            # A per-line check only decides for its own line.
            lines = check.move_line_id
        else:
            lines = self.move_line_ids.filtered(
                lambda ml: ml.product_id == check.product_id and ml.quantity > 0
                and (not lot_names or (ml.lot_id.name or ml.lot_name) in lot_names))
            # Lines another check passed (e.g. the good part of a split lot) stay.
            passed = self.rm_qc_check_ids.filtered(
                lambda c: c.quality_state == 'pass' and c.move_line_id).move_line_id
            lines -= passed
        if not lines:
            return bool(check.failure_location_id)
        to_move = lines.filtered(lambda ml: ml.location_dest_id != location)
        if to_move:
            self._rm_qc_move_lines_to_location(to_move, location)
            self.message_post(body=_(
                'RM QC failed for %(product)s (%(lots)s): %(qty)s sent to %(location)s.',
                product=check.product_id.display_name,
                lots=', '.join(sorted(lot_names)) or _('no batch'),
                qty=sum(to_move.mapped('quantity')),
                location=location.display_name))
        if check.failure_location_id != location:
            check.sudo().failure_location_id = location
        return True

    def _rm_qc_move_lines_to_location(self, lines, location):
        """Send these receipt lines to ``location`` the way Odoo's quality
        failure does: when only part of a move fails, the failed quantity is
        split into its own move, so the next step (e.g. Storage) only gets
        the good quantity."""
        for move, move_lines in lines.grouped('move_id').items():
            qty = sum(ml.product_uom_id._compute_quantity(ml.quantity, move.product_uom)
                      for ml in move_lines)
            if move.product_uom.compare(qty, move.quantity) >= 0:
                move.write({'location_dest_id': location.id, 'location_final_id': False})
                move_lines.write({'location_dest_id': location.id})
                continue
            new_move = move.copy({
                'picking_id': move.picking_id.id,
                'product_uom_qty': qty,
                'location_dest_id': location.id,
                'location_final_id': False,
                'move_orig_ids': [Command.set(move.move_orig_ids.ids)],
                'move_dest_ids': False,
                'state': move.state,
                'picked': move.picked,
            })
            move.with_context(do_not_unreserve=True).product_uom_qty = move.product_uom_qty - qty
            move_lines.write({'move_id': new_move.id, 'location_dest_id': location.id})
        return True

    def _rm_qc_requires_finished_qc(self):
        value = self.env['ir.config_parameter'].sudo().get_param(REQUIRE_QC_PARAM, '1')
        return str(value).strip().lower() not in ('0', 'false', 'no', 'off')

    def button_validate(self):
        if self.env.context.get('rm_qc_skip_validation_gate'):
            return super().button_validate()
        receipts = self.filtered(
            lambda p: p.picking_type_id.rm_qc_inspect and p._rm_qc_expected_rows())
        if receipts:
            # 1) Failed lots go to the Control Point's Failure Location
            #    (e.g. WH/Quarantine), exactly like Odoo's own Fail popup.
            #    Only an out-of-spec reading that was not judged yet, or a
            #    failed lot with no Failure Location configured, blocks.
            blocked = []
            for picking in receipts:
                for check in picking._rm_qc_relevant_checks():
                    lots = ', '.join(check.lot_ids.mapped('name')) or _('no batch')
                    label = '%s - %s (%s)' % (picking.name, check.product_id.display_name, lots)
                    if check.quality_state == 'none' and check.rm_qc_failed_count:
                        blocked.append(label + _(': out-of-spec reading, click Pass or Fail'))
                    elif check.quality_state == 'fail':
                        if not picking._rm_qc_send_failed_to_failure_location(check):
                            blocked.append(label + _(': failed, but its Control Point has no Failure Location'))
                            continue
                    if check.quality_state in ('pass', 'fail'):
                        picking._rm_qc_sync_native_checks(check)
            if blocked:
                raise UserError(_(
                    'RM QC is not settled, so this receipt cannot be validated:\n%s\n\n'
                    'Judge the inspection (Pass / Fail), or set a Failure Location '
                    '(e.g. WH/Quarantine) on the Control Point.'
                ) % '\n'.join(blocked))

            # 2) Inspection must be finished before stock is received.
            if self._rm_qc_requires_finished_qc():
                receipts._rm_qc_ensure_checks()
                unfinished = self.env['quality.check']
                for picking in receipts:
                    unfinished |= picking._rm_qc_relevant_checks().filtered(
                        lambda c: c.quality_state not in ('pass', 'fail'))
                if unfinished:
                    next_action = receipts._rm_qc_checks_action(_('Complete RM QC first'))
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'title': _('RM QC not finished'),
                            'message': _('%s inspection(s) must pass before this receipt '
                                         'can be validated. Enter the results, then '
                                         'validate again.') % len(unfinished),
                            'type': 'warning',
                            'sticky': False,
                            'next': next_action,
                        },
                    }
        return super().button_validate()
