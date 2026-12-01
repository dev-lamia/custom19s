from odoo import fields, models


class QualityPoint(models.Model):
    _inherit = 'quality.point'

    rm_qc_specification_count = fields.Integer(
        string='QC Standards', compute='_compute_rm_qc_specification_count')

    def _rm_qc_specification_domain(self):
        """QC Standards of the products this Control Point covers.
        No product and no category on the point means it covers every product."""
        self.ensure_one()
        if not self.product_ids and not self.product_category_ids:
            return []
        domain = [('product_tmpl_id', 'in', self.product_ids.product_tmpl_id.ids)]
        if self.product_category_ids:
            domain = ['|'] + domain + [
                ('product_tmpl_id.categ_id', 'child_of', self.product_category_ids.ids)]
        return domain

    def _compute_rm_qc_specification_count(self):
        Spec = self.env['rm.qc.specification']
        for point in self:
            point.rm_qc_specification_count = Spec.search_count(
                point._rm_qc_specification_domain())

    def action_rm_qc_open_specifications(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'quality_rm_spec_sampling.action_rm_qc_spec')
        action['domain'] = self._rm_qc_specification_domain()
        return action
