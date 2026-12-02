from odoo import models, fields, api, _


class ResUsers(models.Model):
    _inherit = "res.users"

    disable_form_autosave_pref = fields.Boolean(
        string="Disable Form Auto Save",
        default=True,
        help=(
            "When enabled, form changes are not saved silently; you must save "
            "explicitly."
        ),
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["disable_form_autosave_pref"]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ["disable_form_autosave_pref"]

    @api.model
    def get_disable_form_autosave(self):
        return bool(self.env.user.sudo().disable_form_autosave_pref)
