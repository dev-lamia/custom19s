/** @odoo-module **/

import { Dialog } from "@web/core/dialog/dialog";
import { Component, useState } from "@odoo/owl";

export class UnsavedChangesDialog extends Component {
    static template = "disable_form_autosave.UnsavedChangesDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        title: String,
        body: String,
        save: Function,
        stay: Function,
        discard: Function,
    };

    setup() {
        this.state = useState({ processing: false });
        this.env.dialogData.dismiss = async () => {
            await this.props.stay();
        };
    }

    async _run(callback, closeOnSuccess = true) {
        if (this.state.processing) {
            return;
        }
        this.state.processing = true;
        try {
            const result = await callback();
            if (result === false) {
                this.state.processing = false;
                return;
            }
            if (closeOnSuccess) {
                this.props.close();
            }
        } catch (error) {
            this.state.processing = false;
            throw error;
        }
    }

    async onSave() {
        return this._run(this.props.save);
    }

    async onStay() {
        return this._run(this.props.stay);
    }

    async onDiscard() {
        return this._run(this.props.discard);
    }
}
