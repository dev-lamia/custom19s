/** @odoo-module **/

import { Component } from "@odoo/owl";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";

// Gear menu item on form and list views: opens the Customization Log of the
// current model (Studio and technical changes, from anywhere).
export class CustomizationLogMenu extends Component {
    static template = "ai_assistant.CustomizationLogMenu";
    static components = { DropdownItem };
    static props = {};

    async openLog() {
        // Unprotected services: the dropdown closes (destroying this item) right
        // after selection, and useService() would then drop the RPC result.
        const { orm, action } = this.env.services;
        const result = await orm.call("chatter.log.model", "action_open_for_model", [
            this.env.searchModel.resModel,
        ]);
        if (result) {
            await action.doAction(result);
        }
    }
}

registry.category("cogMenu").add(
    "chatter-log-customization-log",
    {
        Component: CustomizationLogMenu,
        groupNumber: 25,
        isDisplayed: ({ config, searchModel }) =>
            user.isSystem &&
            config?.actionType === "ir.actions.act_window" &&
            ["form", "list", "kanban"].includes(config.viewType) &&
            searchModel?.resModel &&
            searchModel.resModel !== "chatter.log.model",
    },
    { sequence: 50 }
);
