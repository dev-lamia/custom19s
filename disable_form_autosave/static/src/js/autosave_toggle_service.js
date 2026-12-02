/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { reactive } from "@odoo/owl";

export const disableFormAutosaveService = {
    dependencies: ["orm", "notification", "hotkey"],

    start(env, { orm, notification, hotkey }) {
        const state = reactive({ enabled: false, hotkey: "" });
        let toggling = false;
        let registeredHotkey = "";
        let removeHotkey = null;

        function applyHotkey() {
            if (state.hotkey === registeredHotkey) {
                return;
            }
            if (removeHotkey) {
                removeHotkey();
                removeHotkey = null;
            }
            registeredHotkey = "";
            if (!state.hotkey) {
                return;
            }
            try {
                removeHotkey = hotkey.add(state.hotkey, toggle, {
                    global: true,
                    bypassEditableProtection: true,
                    // Do not toggle while the user is recording a new shortcut.
                    isAvailable: (target) => !target?.closest?.(".o_dfa_hotkey_capture"),
                });
                registeredHotkey = state.hotkey;
            } catch (error) {
                console.warn("disable_form_autosave: invalid shortcut", state.hotkey, error);
            }
        }

        async function load() {
            const config = await orm.call(
                "res.users",
                "get_disable_form_autosave_config",
                []
            );
            state.enabled = Boolean(config.enabled);
            state.hotkey = config.hotkey || "";
            applyHotkey();
            return state.enabled;
        }

        async function toggle() {
            if (toggling) {
                return;
            }
            toggling = true;
            try {
                state.enabled = await orm.call(
                    "res.users",
                    "toggle_disable_form_autosave",
                    []
                );
                notification.add(
                    state.enabled
                        ? _t("Form auto save is OFF. Save your changes manually.")
                        : _t("Form auto save is ON."),
                    { type: state.enabled ? "warning" : "success" }
                );
            } finally {
                toggling = false;
            }
        }

        // Load once at startup so the user's shortcut works on every screen,
        // not only after a form view has been opened.
        load().catch(() => {});

        return { state, load, toggle };
    },
};

registry.category("services").add("disable_form_autosave", disableFormAutosaveService);
