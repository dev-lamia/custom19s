/** @odoo-module **/
import { Component, useState, useRef, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class AiChat extends Component {
    static template = "odoo_ai_assistant.Chat";
    setup() {
        this.orm = useService("orm");
        this.messagesRef = useRef("messages");
        this.state = useState({ open: false, question: "", busy: false, messages: [] });
        useEffect(() => {
            const el = this.messagesRef.el;
            if (el) el.scrollTop = el.scrollHeight;
        }, () => [this.state.open, this.state.messages.length, this.state.busy]);
    }
    toggle() { this.state.open = !this.state.open; }
    clear() { this.state.messages = []; }
    onKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
            this.ask(ev);
        }
    }
    async ask(ev) {
        ev.preventDefault();
        const question = this.state.question.trim();
        if (!question || this.state.busy) return;
        this.state.question = "";
        this.state.busy = true;
        this.state.messages.push({ text: question, user: true });
        try {
            const result = await this.orm.call("ai.assistant.service", "ask", [question]);
            this.state.messages.push({ text: result.answer, data: result.data ? JSON.stringify(result.data, null, 2) : "", user: false });
        } catch (error) {
            this.state.messages.push({ text: error.data?.message || "Request failed. Contact your administrator.", user: false });
        } finally { this.state.busy = false; }
    }
}
registry.category("systray").add("odoo_ai_assistant.chat", { Component: AiChat }, { sequence: 30 });
