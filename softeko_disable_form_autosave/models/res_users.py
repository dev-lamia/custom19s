from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

HOTKEY_MODIFIERS = ("alt", "control", "shift")
HOTKEY_KEYS = set("abcdefghijklmnopqrstuvwxyz0123456789") | {
    "arrowleft", "arrowright", "arrowup", "arrowdown", "pageup", "pagedown",
    "home", "end", "backspace", "enter", "tab", "delete", "space", "<", ">",
}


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
    dfa_save_hotkey = fields.Char(
        string="Save Shortcut",
        default="control+s",
        help=(
            "Your own keyboard shortcut to save the open form. "
            "Click the field and press your key combination "
            "(must include Alt or Ctrl). Leave empty for no shortcut."
        ),
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + [
            "disable_form_autosave_pref",
            "dfa_save_hotkey",
        ]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + [
            "disable_form_autosave_pref",
            "dfa_save_hotkey",
        ]

    @api.constrains("dfa_save_hotkey")
    def _check_dfa_save_hotkey(self):
        for user in self:
            hotkey = (user.dfa_save_hotkey or "").strip().lower()
            if not hotkey:
                continue
            parts = hotkey.split("+")
            key, modifiers = parts[-1], parts[:-1]
            if (
                key not in HOTKEY_KEYS
                or any(m not in HOTKEY_MODIFIERS for m in modifiers)
                or len(set(modifiers)) != len(modifiers)
                or not ({"alt", "control"} & set(modifiers))
            ):
                raise ValidationError(_(
                    "Invalid shortcut '%(hotkey)s'. Use Alt or Ctrl together with "
                    "a letter, number or arrow key, e.g. Ctrl + S.",
                    hotkey=user.dfa_save_hotkey,
                ))

    @api.model
    def get_disable_form_autosave(self):
        return bool(self.env.user.sudo().disable_form_autosave_pref)

    @api.model
    def get_disable_form_autosave_config(self):
        user = self.env.user.sudo()
        return {
            "enabled": bool(user.disable_form_autosave_pref),
            "hotkey": (user.dfa_save_hotkey or "").strip().lower(),
        }
