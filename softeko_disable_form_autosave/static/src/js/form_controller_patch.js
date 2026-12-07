/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";
import { onMounted, onWillStart, onWillUnmount } from "@odoo/owl";

import { UnsavedChangesDialog } from "./unsaved_changes_dialog";

patch(FormController.prototype, {
    setup() {
        super.setup(...arguments);
        this.autosaveToggle = useService("disable_form_autosave");
        this._dfaHotkeyService = useService("hotkey");
        this._dfaRemoveSaveHotkey = null;

        onWillStart(async () => {
            await this.autosaveToggle.load();
        });

        // User's own save shortcut (from Preferences). Registered like Odoo's
        // own form hotkeys: it only fires for the form that is currently
        // active (e.g. not for the form behind an open dialog).
        onMounted(() => {
            const { enabled, saveHotkey } = this.autosaveToggle.state;
            if (!enabled || !saveHotkey) {
                return;
            }
            try {
                this._dfaRemoveSaveHotkey = this._dfaHotkeyService.add(
                    saveHotkey,
                    () => this._dfaSaveFromHotkey(),
                    {
                        bypassEditableProtection: true,
                        isAvailable: (target) =>
                            !target?.closest?.(".o_dfa_hotkey_capture"),
                    }
                );
            } catch (error) {
                console.warn("disable_form_autosave: invalid save shortcut", saveHotkey, error);
            }
        });

        onWillUnmount(() => {
            if (this._dfaRemoveSaveHotkey) {
                this._dfaRemoveSaveHotkey();
                this._dfaRemoveSaveHotkey = null;
            }
        });
    },

    async _dfaSaveFromHotkey() {
        if (!this.model.root.isInEdition || !(await this._hasUnsavedChanges())) {
            return;
        }
        return this.saveButtonClicked();
    },

    get disableFormAutoSave() {
        return this.autosaveToggle.state.enabled;
    },

    async onRecordSaved(record, changes) {
        const result = await super.onRecordSaved(...arguments);
        if (
            record.resModel === "res.users" &&
            changes &&
            ("disable_form_autosave_pref" in changes ||
                "dfa_save_hotkey" in changes)
        ) {
            await this.autosaveToggle.load();
        }
        return result;
    },

    /**
     * @param {Object} [options]
     * @param {boolean} [options.includeNew=true] count an untouched new record as
     *   unsaved. Leaving a form passes false: an empty New form has nothing to lose,
     *   so Odoo does not ask (and does not ask a second time after Discard).
     */
    async _hasUnsavedChanges({ includeNew = true } = {}) {
        return (await this.model.root.isDirty()) || (includeNew && this.model.root.isNew);
    },

    async _confirmUnsavedChanges(options) {
        if (!(await this._hasUnsavedChanges(options))) {
            return true;
        }

        return new Promise((resolve) => {
            this.dialogService.add(UnsavedChangesDialog, {
                title: _t("Unsaved changes"),
                body: _t("Would you like to save your changes?"),
                save: async () => {
                    const saved = await this.save({
                        reload: false,
                        onError: (error, options) =>
                            this.onSaveError(error, options, true),
                    });
                    if (saved === false) {
                        return false;
                    }
                    resolve(true);
                    return true;
                },
                stay: async () => {
                    resolve(false);
                    return true;
                },
                discard: async () => {
                    await this.model.root.discard();
                    resolve(true);
                    return true;
                },
            });
        });
    },

    beforeVisibilityChange() {
        if (this.disableFormAutoSave) {
            return;
        }
        return super.beforeVisibilityChange(...arguments);
    },

    async beforeLeave(options = {}) {
        if (!this.disableFormAutoSave) {
            return super.beforeLeave(...arguments);
        }

        const leaving = { includeNew: false };
        if (options.forceLeave || !(await this._hasUnsavedChanges(leaving))) {
            return true;
        }

        return this._confirmUnsavedChanges(leaving);
    },

    async beforeUnload(ev) {
        if (!this.disableFormAutoSave) {
            return super.beforeUnload(...arguments);
        }

        if (await this._hasUnsavedChanges({ includeNew: false })) {
            ev.preventDefault();
            ev.returnValue = "Unsaved changes";
            return false;
        }
        return true;
    },

    async onPagerUpdate(params) {
        const leaving = { includeNew: false };
        if (!this.disableFormAutoSave || !(await this._hasUnsavedChanges(leaving))) {
            return super.onPagerUpdate(...arguments);
        }

        const canProceed = await this._confirmUnsavedChanges(leaving);
        if (canProceed) {
            return super.onPagerUpdate(params);
        }
    },

    async create() {
        const leaving = { includeNew: false };
        if (!this.disableFormAutoSave || !(await this._hasUnsavedChanges(leaving))) {
            return super.create(...arguments);
        }

        const canProceed = await this._confirmUnsavedChanges(leaving);
        if (canProceed) {
            return super.create(...arguments);
        }
    },

    async shouldExecuteAction(item) {
        if (
            this.disableFormAutoSave &&
            !item.skipSave &&
            (await this._hasUnsavedChanges())
        ) {
            return this._confirmUnsavedChanges();
        }
        return super.shouldExecuteAction(...arguments);
    },

    async beforeExecuteActionButton(clickParams) {
        const isManualSave = clickParams.special === "save";
        const isCancel = clickParams.special === "cancel";

        // A button in a pop-up form (e.g. "Update Preferences") is the user's
        // explicit confirm of that form: run it without asking first.
        const inPopup = Boolean(this.env.inDialog);
        if (
            this.disableFormAutoSave &&
            !isManualSave &&
            !isCancel &&
            !inPopup &&
            (await this._hasUnsavedChanges())
        ) {
            return this._confirmUnsavedChanges();
        }
        return super.beforeExecuteActionButton(...arguments);
    },
});
