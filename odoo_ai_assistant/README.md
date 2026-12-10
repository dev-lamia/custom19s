# Odoo AI Assistant — zero-configuration edition

| Information | Value |
|---|---|
| Version | 19.0.2.1.0 |
| Author | Softeko_Lamia |
| Documentation updated | 2026-12-10 |
| Status | Static validation only; runtime not tested |

## Installation / upgrade
Replace the old addon directory (same technical name), restart Odoo, upgrade `odoo_ai_assistant` in Apps or use `odoo-bin -d DATABASE -u odoo_ai_assistant --stop-after-init`. Refresh the browser. No API key, policies, or new group assignment is required. Existing policy records are retained but ignored; their menu is hidden.

## Usage
Click AI in the backend top bar. Type `help` to see supported accessible modules. Examples: `sales count`, `sales list`, `pending purchase list`, `sales count today`, `sales count this month`, `crm count`, `inventory list`, `project task count`, `manufacturing count`. Supported grammar is deliberately limited to one module, count/list, optional supported status and date filters. Unsupported wording is rejected. No conversational LLM, arbitrary analytics, accounting, HR, stock quantity, or custom module discovery in this release.

## Security
`models/assistant.py` uses fixed business adapters, existing group membership, ACLs, record rules, field visibility and the user's default company. No sudo, SQL, external AI calls or writes to business records. Lists expose only explicitly listed stored noncomputed scalar fields and are capped at 50. No cross-company selection. This is a deterministic assistant, not a general AI chatbot. Legacy policy model is retained only for migration compatibility.

## Proposed tests (not executed)
Install and upgrade in a development DB; test sales manager and restricted sales user; verify purchase denial for sales-only user, record rule filtering, company isolation, date filters and unsupported questions; compare counts against Odoo list views. Verify top bar assets and hidden policy menu. Test no optional apps installed.

## Chat interface
The panel is rendered through an OWL portal into the document body to avoid the systray stacking context. It opens on the right, scrolls messages automatically, and supports Enter to send and Shift+Enter for a new line. Test on the app launcher and form views after upgrading.
