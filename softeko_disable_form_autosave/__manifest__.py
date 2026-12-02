{
    "name": "Disable Form Auto Save",
    "version": "19.0.1.0.7",
    "summary": "Disable silent form auto-save and require explicit saving",
    "author": "Softeko",
    "maintainer": "Softeko",
    "website": "https://www.softeko.co/",
    "support": "contact@softeko.co",
    "category": "Customizations",
    "license": "LGPL-3",
    "depends": ["web"],
    # Renamed from disable_form_autosave: both together would patch the form view twice.
    "excludes": ["disable_form_autosave"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/res_users_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "softeko_disable_form_autosave/static/src/js/autosave_toggle_service.js",
            "softeko_disable_form_autosave/static/src/js/hotkey_capture_field.js",
            "softeko_disable_form_autosave/static/src/xml/hotkey_capture_field.xml",
            "softeko_disable_form_autosave/static/src/js/unsaved_changes_dialog.js",
            "softeko_disable_form_autosave/static/src/js/form_controller_patch.js",
            "softeko_disable_form_autosave/static/src/xml/unsaved_changes_dialog.xml",
        ],
    },
    "images": ["static/description/images/cover_animation.gif"],
    "installable": True,
    "application": False,
}
