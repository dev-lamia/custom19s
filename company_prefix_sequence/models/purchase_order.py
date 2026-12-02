import re
from collections import Counter
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    rfq_reference = fields.Char(
        string='RFQ',
        readonly=True,
        copy=False,
        index=True,
        tracking=True,
        help='RFQ reference kept when the RFQ is confirmed into a Purchase Order.',
    )

    _CUSTOM_RFQ_RE = re.compile(
        r'(?<![A-Z0-9\"\'])'
        r'(?P<reference>[A-Z0-9]{1,5}/(?P<month>\d{2})/'
        r'(?P<year>\d{2})-R(?P<number>\d+))'
        r'(?!\d)',
        re.IGNORECASE,
    )
    _CUSTOM_PO_RE = re.compile(
        r'^(?P<prefix>[^/]+)/(?P<month>\d{2})/(?P<year>\d{2})-P(?P<number>\d+)$',
        re.IGNORECASE,
    )
    _LEGACY_PO_RE = re.compile(
        r'^PO(?P<year>\d{2})-(?P<number>\d+)$',
        re.IGNORECASE,
    )

    def _get_sequence_record(self, stage_code):
        xmlid_map = {
            'R': 'company_prefix_sequence.seq_purchase_rfq_global_yearly',
            'P': 'company_prefix_sequence.seq_purchase_order_global_yearly',
        }
        sequence = self.env.ref(
            xmlid_map[stage_code],
            raise_if_not_found=False,
        )
        if not sequence:
            raise UserError(
                _(
                    'Global %s sequence not found. Please upgrade the module.'
                )
                % ('RFQ' if stage_code == 'R' else 'purchase order')
            )
        return sequence

    def _build_custom_reference(self, company, stage_code):
        sequence = self._get_sequence_record(stage_code)
        next_number = sequence.sudo().next_by_id()

        prefix = (company.sequence_prefix or '').strip().upper()
        if not prefix:
            prefix = (company.name or 'PO')[:2].upper()

        today = date.today()
        return (
            f"{prefix}/{today.strftime('%m')}/{today.strftime('%y')}"
            f"-{stage_code}{next_number}"
        )

    @api.model
    def _extract_rfq_reference(self, values):
        for value in values:
            if not value:
                continue
            match = self._CUSTOM_RFQ_RE.search(str(value).strip())
            if match:
                return match.group('reference').upper()
        return False

    @api.model
    def _extract_rfq_number(self, reference):
        if not reference:
            return False
        match = self._CUSTOM_RFQ_RE.search(str(reference).strip())
        return int(match.group('number')) if match else False

    @api.model
    def _extract_rfq_year(self, reference):
        if not reference:
            return False
        match = self._CUSTOM_RFQ_RE.search(str(reference).strip())
        if not match:
            return False
        return 2000 + int(match.group('year'))

    def _historical_rfq_reference(self):
        self.ensure_one()
        if self.rfq_reference:
            return self._extract_rfq_reference([self.rfq_reference])
        return self._extract_rfq_reference([self.name])

    def _is_migrated_legacy_po(self):
        """Return True for imported legacy POxx-xxx purchase references."""
        self.ensure_one()
        return bool(self._LEGACY_PO_RE.match((self.name or '').strip()))

    def _is_rfq_sequence_consumer(self):
        """Whether this record actually consumed this module's RFQ sequence."""
        self.ensure_one()

        # PO26-xxx / PO25-xxx etc. are migrated purchase orders. They arrived
        # with an explicit imported name, so create() did not generate an -R
        # reference and they must never be counted in RFQ reconstruction.
        if self._is_migrated_legacy_po():
            return False

        if self._historical_rfq_reference():
            return True

        name = (self.name or '').strip()

        # Only this module's current -P format can safely represent a renamed
        # RFQ when no exact historical -R trace remains.
        if self._CUSTOM_PO_RE.match(name):
            return self.state in ('purchase', 'done', 'cancel')

        return False

    def _get_legacy_rfq_from_related_documents(
        self,
        chatter_candidates=None,
    ):
        """Recover an exact historical RFQ reference from existing records."""
        self.ensure_one()

        candidates = list(chatter_candidates or [])
        candidates += [self.origin, self.partner_ref]
        candidates += self.order_line.move_ids.mapped('origin')

        if 'reference_ids' in self._fields:
            candidates += self.reference_ids.mapped('name')

        candidates += self.picking_ids.mapped('origin')
        candidates += self.invoice_ids.mapped('invoice_origin')

        return self._extract_rfq_reference(candidates)

    def _format_reconstructed_rfq(self, sequence_number):
        """Rebuild the original RFQ display reference from sequence history."""
        self.ensure_one()

        prefix = (self.company_id.sequence_prefix or '').strip().upper()
        if not prefix:
            prefix = (self.company_id.name or 'PO')[:2].upper()

        # _build_custom_reference() historically used Python date.today().
        # create_date is stored in UTC, so use its UTC calendar date here rather
        # than user timezone conversion around midnight.
        create_datetime = self.create_date or fields.Datetime.now()
        create_datetime = fields.Datetime.to_datetime(create_datetime)

        return (
            f"{prefix}/{create_datetime.strftime('%m')}/"
            f"{create_datetime.strftime('%y')}-R{sequence_number:04d}"
        )

    @api.model
    def _get_rfq_sequence_generated_counts(self):
        """Return {year: generated_count} from Odoo's RFQ date ranges."""
        sequence = self._get_sequence_record('R').sudo()
        ranges = self.env['ir.sequence.date_range'].sudo().search([
            ('sequence_id', '=', sequence.id),
        ])

        generated_by_year = {}
        increment = sequence.number_increment or 1
        for date_range in ranges:
            if not date_range.date_from:
                continue
            next_number = date_range.number_next or 1
            generated_by_year[date_range.date_from.year] = max(
                next_number - increment,
                0,
            )
        return generated_by_year

    @api.model
    def _assign_reconstructed_rfq(self, order, sequence_number):
        if order.rfq_reference or sequence_number <= 0:
            return False

        order.with_context(tracking_disable=True).sudo().write({
            'rfq_reference': order._format_reconstructed_rfq(sequence_number),
        })
        return True

    @api.model
    def _reconstruct_missing_rfq_sequence_history(self):
        """
        Recover RFQs which no longer exist in any related document.

        The RFQ sequence is consumed when a purchase.order is created, while
        the PO sequence is consumed later on confirmation. Therefore PO number
        and RFQ number are intentionally not expected to match.

        This migration uses purchase record creation order plus existing RFQ
        anchors, but ONLY for records created by this module's R -> P flow.
        Imported POxx-xxx records are intentionally excluded because they did
        not consume this module's RFQ sequence.
        """
        all_orders = self.sudo().search([], order='id')
        if not all_orders:
            return

        generated_by_year = self._get_rfq_sequence_generated_counts()
        orders_by_year = {}

        for order in all_orders:
            reference = order._historical_rfq_reference()
            year = self._extract_rfq_year(reference)
            if not year:
                create_datetime = order.create_date or fields.Datetime.now()
                year = fields.Datetime.to_datetime(create_datetime).year
            orders_by_year.setdefault(year, []).append(order)

        for year, year_orders in orders_by_year.items():
            sequence_rows = [
                order
                for order in year_orders
                if order._is_rfq_sequence_consumer()
            ]
            if not sequence_rows:
                continue

            def get_anchors():
                anchors = []
                for index, row in enumerate(sequence_rows):
                    number = self._extract_rfq_number(
                        row._historical_rfq_reference()
                    )
                    if number is not False:
                        anchors.append((index, number))
                return anchors

            anchors = get_anchors()
            if not anchors:
                continue

            # Pass 1: exact segments between two known RFQ anchors. Migrated
            # POxx-xxx records are absent from sequence_rows, so they cannot
            # shift or receive reconstructed RFQ numbers.
            for (left_index, left_number), (
                right_index,
                right_number,
            ) in zip(anchors, anchors[1:]):
                row_distance = right_index - left_index
                number_distance = right_number - left_number
                if row_distance != number_distance or row_distance <= 1:
                    continue

                for index in range(left_index + 1, right_index):
                    order = sequence_rows[index]
                    self._assign_reconstructed_rfq(
                        order,
                        left_number + (index - left_index),
                    )

            anchors = get_anchors()

            # Pass 2: derive the start index of R0001. For an anchor at row i
            # with Rnnnn, start_index = i - (nnnn - 1). Multiple agreeing
            # anchors prove where this yearly RFQ run begins even if the module
            # was installed part-way through the year.
            start_votes = Counter(
                index - (number - 1)
                for index, number in anchors
                if number > 0
            )
            if not start_votes:
                continue

            start_index, vote_count = start_votes.most_common(1)[0]
            has_r0001_anchor = any(number == 1 for _, number in anchors)
            if start_index < 0 or (vote_count < 2 and not has_r0001_anchor):
                continue

            generated_count = generated_by_year.get(year)
            if generated_count:
                end_index = start_index + generated_count
            else:
                end_index = len(sequence_rows)

            end_index = min(end_index, len(sequence_rows))
            if start_index >= end_index:
                continue

            # Validate every known anchor inside the proposed mapped run before
            # using it. An imported PO with a manually supplied name would shift
            # the rank and fail this check rather than silently corrupt history.
            valid_run = True
            for index, number in anchors:
                if start_index <= index < end_index:
                    expected = index - start_index + 1
                    if number != expected:
                        valid_run = False
                        break

            if not valid_run:
                continue

            for index in range(start_index, end_index):
                order = sequence_rows[index]
                self._assign_reconstructed_rfq(
                    order,
                    index - start_index + 1,
                )

    def _sync_receipt_source_documents(self):
        """Keep receipt Source Document equal to the confirmed PO number."""
        for order in self:
            if not order.name:
                continue

            pickings = order.picking_ids.sudo().filtered(
                lambda picking: picking.origin != order.name
            )
            if pickings:
                pickings.with_context(
                    tracking_disable=True,
                ).write({'origin': order.name})

    @api.model
    def _clear_invalid_quoted_rfq_references(self, orders):
        """Clear RFQ values that were backfilled with a quote prefix."""
        invalid_orders = orders.filtered(
            lambda po: po.rfq_reference
            and str(po.rfq_reference).strip().startswith(('\"', "'"))
        )
        if invalid_orders:
            invalid_orders.with_context(tracking_disable=True).sudo().write({
                'rfq_reference': False,
            })
        return invalid_orders

    @api.model
    def _sync_legacy_purchase_history(self):
        """Backfill historical RFQs first, then normalize receipt origins."""
        orders = self.sudo().search([
            ('state', 'in', ['purchase', 'done', 'cancel']),
        ])

        # v9 could store values such as "TT/08/26-R0159 from quoted
        # historical text. Those values are not accepted as RFQ history and
        # must remain blank instead of being normalized into a guessed RFQ.
        invalid_quoted_orders = self._clear_invalid_quoted_rfq_references(
            orders
        )

        # v8 incorrectly treated migrated POxx-xxx rows as RFQ sequence
        # consumers. Clean those generated values during upgrade. These rows
        # were imported with an explicit PO name and therefore never had an
        # RFQ generated by this module.
        migrated_orders = orders.filtered(
            lambda po: po._is_migrated_legacy_po() and po.rfq_reference
        )
        if migrated_orders:
            migrated_orders.with_context(tracking_disable=True).sudo().write({
                'rfq_reference': False,
            })

        invalid_quoted_ids = set(invalid_quoted_orders.ids)
        missing_orders = orders.filtered(
            lambda po: not po.rfq_reference
            and not po._is_migrated_legacy_po()
            and po.id not in invalid_quoted_ids
        )

        chatter_by_order = {order.id: [] for order in missing_orders}
        if missing_orders:
            messages = self.env['mail.message'].sudo().search([
                ('model', '=', 'purchase.order'),
                ('res_id', 'in', missing_orders.ids),
            ], order='date asc, id asc')

            for message in messages:
                candidates = chatter_by_order.setdefault(message.res_id, [])
                candidates.extend([
                    message.record_name,
                    message.subject,
                    message.body,
                ])
                for tracking in message.tracking_value_ids.sudo():
                    candidates.extend([
                        tracking.old_value_char,
                        tracking.new_value_char,
                        tracking.old_value_text,
                        tracking.new_value_text,
                    ])

        # Use exact traces wherever they still exist.
        for order in missing_orders:
            rfq_reference = order._get_legacy_rfq_from_related_documents(
                chatter_candidates=chatter_by_order.get(order.id),
            )
            if rfq_reference:
                order.with_context(tracking_disable=True).sudo().write({
                    'rfq_reference': rfq_reference,
                })

        # Do not synthesize missing historical RFQs from sequence position.
        # A historical RFQ is populated only when an exact clean R-reference
        # can be recovered from the order or its related records.

        orders._sync_receipt_source_documents()
        return True

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals_list = []

        for vals in vals_list:
            vals = dict(vals or {})

            incoming_name = vals.get('name')
            if isinstance(incoming_name, str):
                incoming_name = incoming_name.strip()

            # Keep any value coming from an import sheet or explicit integration.
            if incoming_name not in (None, False, '', '/', 'New'):
                prepared_vals_list.append(vals)
                continue

            company_id = vals.get('company_id') or self.env.company.id
            company = self.env['res.company'].sudo().browse(company_id)
            vals['name'] = self._build_custom_reference(company, 'R')
            prepared_vals_list.append(vals)

        records = super().create(prepared_vals_list)

        missing_name_orders = records.filtered(
            lambda order: not order.name
            or str(order.name).strip() in ('', '/', 'New')
        )
        for order in missing_name_orders:
            company = order.company_id.sudo() or self.env.company
            order.sudo().write({
                'name': order._build_custom_reference(company, 'R'),
            })

        return records

    def button_confirm(self):
        # Persist the RFQ BEFORE standard confirmation changes state. In Odoo 19
        # mail tracking is finalized at precommit, so chatter cannot be relied on
        # as the sole historical store after the document is renamed to -P.
        for order in self:
            if order.rfq_reference:
                continue
            rfq_reference = order._extract_rfq_reference([order.name])
            if rfq_reference:
                order.sudo().write({'rfq_reference': rfq_reference})

        result = super().button_confirm()

        for order in self:
            state = getattr(order, 'state', False)
            if state not in ('purchase', 'done'):
                continue

            if not (order.name and '-P' in order.name.upper()):
                company = order.company_id.sudo()
                order.sudo().write({
                    'name': order._build_custom_reference(company, 'P'),
                })

            order._sync_receipt_source_documents()

        return result
