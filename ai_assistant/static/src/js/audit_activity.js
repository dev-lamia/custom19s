/** @odoo-module **/
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

registry.category("services").add("chatter_audit_activity", {
    dependencies: ["action"],
    start(env, { action }) {
        let lastView = "";
        let queue = [];
        const add = (event) => { if (queue.length < 150) queue.push(event); };
        const flush = () => {
            if (!queue.length) return;
            const events = queue.splice(0, 30);
            rpc("/web/dataset/call_kw/global.audit.log/record_web_activity", {
                model: "global.audit.log", method: "record_web_activity", args: [events], kwargs: {},
            }, { silent: true }).catch(() => {});
        };
        const view = () => {
            const c = action.currentController;
            return { model: c?.props?.resModel || "web.client", view: c?.view?.type || "" };
        };
        env.bus.addEventListener("ACTION_MANAGER:UI-UPDATED", () => {
            const v = view();
            const key = JSON.stringify([location.pathname, v]);
            if (key !== lastView) { lastView = key; add({ ...v, operation: "view" }); }
        });
        const open = XMLHttpRequest.prototype.open;
        const send = XMLHttpRequest.prototype.send;
        const paths = new WeakMap();
        XMLHttpRequest.prototype.open = function (method, url, ...args) {
            try { const u = new URL(url, location.href); if (u.origin === location.origin) paths.set(this, u.pathname); } catch {}
            return open.call(this, method, url, ...args);
        };
        XMLHttpRequest.prototype.send = function (body) {
            try {
                const path = paths.get(this) || "";
                if (path.startsWith("/web/dataset/") && typeof body === "string") {
                    const p = JSON.parse(body).params || {};
                    const m = p.method || "";
                    if (p.model && !/^(global\.audit\.|chatter\.log\.|mail\.|bus\.)/.test(p.model) && !["create", "write", "unlink", "web_save", "get_views", "fields_get"].includes(m)) {
                        let operation = /search|group/.test(m) ? "search" : /read/.test(m) ? "read" : /export/.test(m) ? "export" : /import|load$/.test(m) ? "import" : "action";
                        const structure = [];
                        const domain = p.kwargs?.domain || p.args?.[0];
                        if (operation === "search" && Array.isArray(domain)) {
                            for (const term of domain) if (Array.isArray(term) && typeof term[0] === "string" && typeof term[1] === "string") structure.push(`${term[0]} ${term[1]}`);
                        }
                        const groups = p.kwargs?.groupby || p.kwargs?.group_by || [];
                        if (Array.isArray(groups)) structure.push(...groups.filter(g => typeof g === "string"));
                        add({ ...view(), model: p.model, operation, method: m, structure });
                    }
                } else if (/^\/report\//.test(path)) add({ ...view(), operation: "report" });
                else if (/^\/web\/export\//.test(path)) add({ ...view(), operation: "export" });
                else if (/^\/web\/content\b/.test(path)) add({ ...view(), operation: "download" });
            } catch { /* telemetry cannot block user requests */ }
            return send.call(this, body);
        };
        setInterval(flush, 3000);
    },
});
