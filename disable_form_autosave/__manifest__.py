{
    "name": "Disable Form Auto Save",
    "version": "19.0.1.0.2",
    "summary": "Disable silent form auto-save and require explicit saving",
    "author": "Softeko_Lamia",
    "category": "Customizations",
    "license": "LGPL-3",
    "depends": ["web", "base_setup"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/res_config_settings_views.xml",
        "views/res_users_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "disable_form_autosave/static/src/js/unsaved_changes_dialog.js",
            "disable_form_autosave/static/src/js/form_controller_patch.js",
            "disable_form_autosave/static/src/xml/unsaved_changes_dialog.xml",
        ],
    },
    "installable": True,
    "application": False,
}
