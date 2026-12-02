from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_draft_invoice_sequence(self):
        sequence = self.env.ref(
            "company_prefix_sequence.seq_customer_invoice_global_yearly",
            raise_if_not_found=False,
        )
        if not sequence:
            raise UserError(
                _(
                    "Global customer invoice sequence not found. "
                    "Please upgrade the module."
                )
            )
        return sequence

    def _build_draft_invoice_reference(self):
        self.ensure_one()
        next_number = self._get_draft_invoice_sequence().sudo().next_by_id()

        company = self.company_id.sudo() or self.env.company
        prefix = (company.sequence_prefix or "").strip().upper()
        if not prefix:
            prefix = (company.name or "INV")[:2].upper()

        sequence_date = (
            self.invoice_date
            or self.date
            or fields.Date.context_today(self)
        )
        return (
            f"{prefix}/{sequence_date.strftime('%m')}/"
            f"{sequence_date.strftime('%y')}-INV{next_number}"
        )

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)

        sale_invoices = moves.filtered(
            lambda move: move.state == "draft"
            and move.move_type == "out_invoice"
            and move.name in (False, "/")
            and (move.invoice_origin or move.invoice_line_ids.sale_line_ids)
        )

        for move in sale_invoices:
            move.sudo().write({"name": move._build_draft_invoice_reference()})

        return moves
