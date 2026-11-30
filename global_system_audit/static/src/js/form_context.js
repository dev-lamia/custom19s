/** @odoo-module **/

// Attach the current tab's saved form route to same-origin RPC requests.
// No session-wide last-record cache: different tabs cannot overwrite each other.
const originalOpen = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function (method, url, ...args) {
    const result = originalOpen.call(this, method, url, ...args);
    try {
        const destination = new URL(url, window.location.href);
        const current = new URL(window.location.href);
        if (destination.origin === current.origin && method.toUpperCase() === 'POST'
            && /^\/(web|web_studio|studio)\//.test(destination.pathname)
            && current.pathname.startsWith('/odoo/')) {
            this.setRequestHeader('X-Chatter-Form-Path', current.pathname);
        }
    } catch {
        // Tracking must not prevent a normal RPC.
    }
    return result;
};
