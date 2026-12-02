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
    disable_form_autosave_hotkey = fields.Char(
        string="Auto Save Shortcut",
        default="alt+shift+s",
        help=(
            "Keyboard shortcut that turns 'Disable Form Auto Save' on/off. "
            "Click the field and press your own key combination "
            "(must include Alt or Ctrl). Leave empty for no shortcut."
        ),
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + [
            "disable_form_autosave_pref",
            "disable_form_autosave_hotkey",
        ]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + [
            "disable_form_autosave_pref",
            "disable_form_autosave_hotkey",
        ]

    @api.constrains("disable_form_autosave_hotkey")
    def _check_disable_form_autosave_hotkey(self):
        for user in self:
            hotkey = (user.disable_form_autosave_hotkey or "").strip().lower()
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
                    "a letter, number or arrow key, e.g. Alt + Shift + S.",
                    hotkey=user.disable_form_autosave_hotkey,
                ))

    @api.model
    def get_disable_form_autosave(self):
        return bool(self.env.user.sudo().disable_form_autosave_pref)

    @api.model
    def get_disable_form_autosave_config(self):
        user = self.env.user.sudo()
        return {
            "enabled": bool(user.disable_form_autosave_pref),
            "hotkey": (user.disable_form_autosave_hotkey or "").strip().lower(),
        }

    @api.model
    def toggle_disable_form_autosave(self):
        user = self.env.user.sudo()
        user.disable_form_autosave_pref = not user.disable_form_autosave_pref
        return bool(user.disable_form_autosave_pref)
