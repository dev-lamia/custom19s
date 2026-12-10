# Odoo AI Assistant — zero-configuration edition

| Information | Value |
|---|---|
| Module | odoo_ai_assistant |
| Odoo version | 19.0 |
| Module version | 19.0.3.0.0 |
| Author | Softeko_Lamia |
| License | LGPL-3 |
| Documentation updated | 2026-12-10 |
| Status | Source reviewed; runtime not tested |

## Installation / upgrade
Replace the old addon directory, restart Odoo, upgrade `odoo_ai_assistant` in Apps or run `odoo-bin -d DATABASE -u odoo_ai_assistant --stop-after-init`, restart the normal server and hard-refresh the browser. No API key, policies or new group assignment is needed. Legacy policies are retained but ignored. The old SCSS asset is removed from the manifest; the body-portal chat uses inline layout styles instead. Other addons' style compilation errors are outside this fix.

## Usage
Click AI in the top bar. Try `hi`, `help`, `sales count`, `how many sales orders`, `SO-0113`, `sale order 30`, `pending purchase list`, `sales count yesterday`, `sales total this month`, `purchase average`, `invoice list`, `crm count`, `inventory list`, `project task count`, `manufacturing count`. References are exact uppercase names for supported prefixes; numeric order shorthand checks a small set of common patterns. Results are capped at 50 rows. Amount aggregates are capped at 5000 records and separated by currency. Document totals include all matching statuses unless filtered; invoice totals are gross document amounts, not net revenue or payments. Supported date/status filters vary by model. Only a limited English/Bangla/Banglish grammar is recognized; unsupported filters are rejected. This is a deterministic assistant, not an LLM. No custom module discovery, HR, arbitrary questions, or persistent history.

## Security and architecture
`models/assistant.py` uses explicit adapters for Sales, Purchase, Inventory, CRM, Project, Manufacturing and Accounting, checks existing groups and read ACLs, and queries through ORM under the current user and default company. Record rules and field access apply. No sudo, SQL, external service, or business writes. Only fixed fields are exposed; stored document totals and currency are read for analytics. `static/src/chat.js` calls the service; `chat.xml` renders escaped text and record cards. Legacy policy model and ACL are retained for upgrade compatibility; policy menu remains hidden.

## Proposed tests (not executed)
- Install/upgrade in a development DB; verify chat at launcher and form views and confirm no style error originating from this addon.
- Check exact order reference, shorthand, counts, list, date and status filters against Odoo views.
- Check totals in multiple currencies, empty results and aggregate limit.
- Test restricted sales user, purchase denial, field access, record rules and default company isolation.
- Test missing optional apps, unsupported filters, and business write requests.
- Test Enter, Shift+Enter, clear, scrolling and escaped message content.

See [CHANGELOG](CHANGELOG.md) for history.
