from odoo import models, fields, api, _


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    disable_form_autosave = fields.Boolean(
        string="Disable Form Auto Save",
        config_parameter="disable_form_autosave.enabled",
        help=(
            "When enabled, Odoo will not silently save dirty form records while "
            "leaving a form, switching browser visibility, paging records, creating "
            "a new record, or executing actions. Users must save explicitly."
        ),
    )
