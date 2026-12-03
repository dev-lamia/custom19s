from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    sequence_prefix = fields.Char(
        string="Sequence Prefix",
        compute="_compute_sequence_prefix",
        inverse="_inverse_sequence_prefix",
        store=False,
        help=(
            "Compatibility field for older/custom company views. "
            "It mirrors Company ID (company_registry) and does not create a database column."
        ),
    )

    # Odoo 20 removed res.company.company_registry; keep this compatibility field working without it.
    def _compute_sequence_prefix(self):
        has_registry = "company_registry" in self._fields
        for company in self:
            company.sequence_prefix = (company.company_registry or "") if has_registry else ""

    def _inverse_sequence_prefix(self):
        if "company_registry" not in self._fields:
            return
        for company in self:
            company.company_registry = company.sequence_prefix or False
