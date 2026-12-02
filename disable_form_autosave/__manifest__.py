{
    "name": "Disable Form Auto Save",
    "version": "19.0.1.0.6",
    "summary": "Disable silent form auto-save and require explicit saving",
    "author": "Softeko_Lamia",
    "category": "Customizations",
    "license": "LGPL-3",
    "depends": ["web"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/res_users_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "disable_form_autosave/static/src/js/autosave_toggle_service.js",
            "disable_form_autosave/static/src/js/hotkey_capture_field.js",
            "disable_form_autosave/static/src/xml/hotkey_capture_field.xml",
            "disable_form_autosave/static/src/js/unsaved_changes_dialog.js",
            "disable_form_autosave/static/src/js/form_controller_patch.js",
            "disable_form_autosave/static/src/xml/unsaved_changes_dialog.xml",
        ],
    },
    "installable": True,
    "application": False,
}
