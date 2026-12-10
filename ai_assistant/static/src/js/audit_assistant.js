/** @odoo-module **/
import { Component, useState, useRef, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { session } from "@web/session";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";

class AiChat extends Component {
    static template = "ai_assistant.AuditAssistant";
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.messagesRef = useRef("messages");
        this.state = useState({ open: false, question: "", busy: false, messages: [] });
        useEffect(() => {
            const el = this.messagesRef.el;
            if (el) el.scrollTop = el.scrollHeight;
        }, () => [this.state.open, this.state.messages.length, this.state.busy]);
    }
    toggle() { this.state.open = !this.state.open; }
    openResults(msg) { if (msg.action) { this.state.open = false; return this.action.doAction(msg.action); } }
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
            const result = await this.orm.call("chatter.audit.assistant", "ask", [question, this.state.messages.slice(-7, -1).map(m => ({text: m.text, user: m.user}))]);
            this.state.messages.push({ text: result.answer, items: result.data?.items || [], action: result.data?.action, user: false });
        } catch (error) {
            this.state.messages.push({ text: "Request failed. Verify AI service configuration and AI Assistant access.", user: false });
        } finally { this.state.busy = false; }
    }
}
registry.category("systray").add("ai_assistant.audit_assistant", { Component: AiChat, isDisplayed: () => Boolean(user.isSystem || (user.isInternalUser && session.ai_assistant_enabled)) }, { sequence: 30 });
