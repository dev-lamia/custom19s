/** @odoo-module **/

import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";

// Remembers, per browser tab, the saved form record that was open just before
// Studio was entered, and sends it with Studio RPCs so the server can post the
// Studio change in that record's chatter.
//
// - sessionStorage is per tab, so tabs never overwrite each other and the
//   context survives a page reload inside Studio.
// - Outside Studio the context always follows the current URL: leaving the form
//   (list, kanban, home menu, another record) replaces or clears it.

const STORAGE_KEY = "ai_assistant.form_context";
const HEADER_PATH = "X-Chatter-Form-Path";
const HEADER_MODEL = "X-Chatter-Form-Model";
const HEADER_STUDIO = "X-Chatter-Studio";

function isStudio() {
    try {
        if (/studio/i.test(browser.location.pathname + browser.location.search)) {
            return true;
        }
        return Boolean(
            document.body?.classList.contains("o_in_studio") ||
                document.querySelector(".o_studio, .o_web_studio_client_action")
        );
    } catch {
        return false;
    }
}

function readContext() {
    try {
        const value = JSON.parse(browser.sessionStorage.getItem(STORAGE_KEY) || "null");
        return value && typeof value.path === "string" ? value : null;
    } catch {
        return null;
    }
}

function writeContext(value) {
    try {
        if (value) {
            browser.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(value));
        } else {
            browser.sessionStorage.removeItem(STORAGE_KEY);
        }
    } catch {
        // Storage can be unavailable (private mode); tracking is best effort.
    }
}

function refresh(actionService) {
    if (isStudio()) {
        return; // keep the record that was open when Studio started
    }
    const { pathname } = browser.location;
    const segments = pathname.split("/").filter(Boolean);
    const last = segments.at(-1) || "";
    if (!["odoo", "scoped_app"].includes(segments[0]) || !/^\d+$/.test(last)) {
        writeContext(null);
        return;
    }
    let model = "";
    try {
        const controller = actionService?.currentController;
        if (controller?.view?.type === "form" && controller.props?.resModel) {
            model = controller.props.resModel;
        }
    } catch {
        model = "";
    }
    writeContext({ path: pathname, model });
}

function contextHeaders(url, method) {
    try {
        if (String(method || "GET").toUpperCase() !== "POST" || !isStudio()) {
            return null;
        }
        const destination = new URL(url, browser.location.href);
        if (destination.origin !== browser.location.origin) {
            return null;
        }
        // Always flag Studio requests, so changes made from a list or kanban
        // (no saved form) still reach the model's Customization Log.
        const headers = { [HEADER_STUDIO]: "1" };
        const context = readContext();
        if (context) {
            headers[HEADER_PATH] = context.path;
            headers[HEADER_MODEL] = context.model || "";
        }
        return headers;
    } catch {
        return null;
    }
}

// XMLHttpRequest: used by Odoo's rpc() for every JSON-RPC call.
const originalOpen = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function (method, url, ...args) {
    const result = originalOpen.call(this, method, url, ...args);
    const headers = contextHeaders(url, method);
    if (headers) {
        try {
            for (const [name, value] of Object.entries(headers)) {
                this.setRequestHeader(name, value);
            }
        } catch {
            // Tracking must never break a normal RPC.
        }
    }
    return result;
};

// fetch: covered too, in case a Studio editor posts without rpc().
const originalFetch = window.fetch;
window.fetch = function (input, init = {}) {
    try {
        const url = input instanceof Request ? input.url : String(input);
        const method = init.method || (input instanceof Request ? input.method : "GET");
        const extra = contextHeaders(url, method);
        if (extra) {
            const headers = new Headers(
                init.headers || (input instanceof Request ? input.headers : undefined)
            );
            for (const [name, value] of Object.entries(extra)) {
                headers.set(name, value);
            }
            init = { ...init, headers };
        }
    } catch {
        // fall through with the original arguments
    }
    return originalFetch.call(this, input, init);
};

export const chatterFormContextService = {
    dependencies: ["action"],
    start(env, { action }) {
        const schedule = () => browser.setTimeout(() => refresh(action), 0);
        // The router pushes the new URL in a timeout right before this event
        // fires, so the deferred refresh reads the final URL.
        env.bus.addEventListener("ACTION_MANAGER:UI-UPDATED", schedule);
        for (const name of ["pushState", "replaceState"]) {
            const original = browser.history[name];
            browser.history[name] = function (...args) {
                const result = original.apply(this, args);
                schedule();
                return result;
            };
        }
        browser.addEventListener("popstate", schedule);
        schedule();
    },
};

registry.category("services").add("ai_assistant_form_context", chatterFormContextService);
