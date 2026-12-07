/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { getActiveHotkey } from "@web/core/hotkeys/hotkey_utils"; // Odoo 20: moved
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component, useProps } from "@odoo/owl";

const MODIFIERS = ["alt", "control", "shift"];
const ALLOWED_KEYS = [
    ..."abcdefghijklmnopqrstuvwxyz0123456789".split(""),
    "arrowleft", "arrowright", "arrowup", "arrowdown",
    "pageup", "pagedown", "home", "end",
    "backspace", "enter", "tab", "delete", "space", "<", ">",
];

export function formatHotkey(hotkey) {
    if (!hotkey) {
        return "";
    }
    const labels = { alt: "Alt", control: "Ctrl", shift: "Shift" };
    return hotkey
        .split("+")
        .map((part) => labels[part] || (part.length === 1 ? part.toUpperCase() : part))
        .join(" + ");
}

export class HotkeyCaptureField extends Component {
    static template = "disable_form_autosave.HotkeyCaptureField";
    props = useProps(standardFieldProps); // OWL 3

    setup() {
        this.notification = useService("notification");
    }

    get value() {
        return this.props.record.data[this.props.name] || "";
    }

    get displayValue() {
        return formatHotkey(this.value);
    }

    setValue(value) {
        this.props.record.update({ [this.props.name]: value || false });
    }

    onClear() {
        this.setValue(false);
    }

    onKeydown(ev) {
        if (this.props.readonly) {
            return;
        }
        const hotkey = getActiveHotkey(ev);
        if (!hotkey || hotkey === "tab" || hotkey === "shift+tab" || hotkey === "escape") {
            return; // keep normal navigation / closing the dialog
        }
        ev.preventDefault();
        ev.stopPropagation();

        if (hotkey === "backspace" || hotkey === "delete") {
            this.setValue(false);
            return;
        }

        const parts = hotkey.split("+");
        const key = parts[parts.length - 1];
        if (MODIFIERS.includes(key)) {
            return; // only a modifier pressed so far, wait for the real key
        }
        const hasModifier = parts.includes("alt") || parts.includes("control");
        if (!hasModifier || !ALLOWED_KEYS.includes(key)) {
            this.notification.add(
                _t("Use Alt or Ctrl together with a letter, number or arrow key (e.g. Ctrl + S)."),
                { type: "warning" }
            );
            return;
        }
        this.setValue(hotkey);
    }
}

registry.category("fields").add("dfa_hotkey_capture", {
    component: HotkeyCaptureField,
    displayName: _t("Keyboard Shortcut"),
    supportedTypes: ["char"],
});
