/** @odoo-module **/

import { registry } from "@web/core/registry";
import { proxy } from "@odoo/owl"; // Odoo 20 / OWL 3: reactive() -> proxy()

/**
 * Keeps the current user's settings:
 *  - enabled: "Disable Form Auto Save" preference
 *  - saveHotkey: the user's own keyboard shortcut to save a form
 */
export const disableFormAutosaveService = {
    dependencies: ["orm"],

    start(env, { orm }) {
        const state = proxy({ enabled: false, saveHotkey: "" });

        async function load() {
            const config = await orm.call(
                "res.users",
                "get_disable_form_autosave_config",
                []
            );
            state.enabled = Boolean(config.enabled);
            state.saveHotkey = config.hotkey || "";
            return state.enabled;
        }

        return { state, load };
    },
};

registry.category("services").add("disable_form_autosave", disableFormAutosaveService);
