# Changelog

## [19.0.9.0.0] - 2026-11-30

- [Added] Customization Log: one record per model (`chatter.log.model`) whose chatter receives every customization of that model — views, fields, field selections, menus, window actions, reports, server actions, automations, access rights and record rules — whether made from a form, a list or kanban, Studio, or Settings > Technical.
- [Added] "General" Customization Log for changes with no model (e.g. app root menus, unmatched Studio report templates).
- [Added] Gear menu item "Customization Log" on form, list and kanban views (Settings administrators only) and Settings > Technical > Customization Logs (debug mode).
- [Changed] Studio requests always send `X-Chatter-Studio`, so list/kanban Studio changes are recognised. Changes made from a saved form still also go to that form's chatter.
- [Changed] Customization notes show readable values (names, labels, field types, groups); domains, code, contexts and expressions are never shown. Created customizations list only filled-in values.
- [Fixed] A single view save no longer creates two notes.
- [Test] 12/12 tests pass on Odoo 19 Community, including headless Chrome tests for the gear menu and Studio context, and the switch-over from `global_system_audit`.

## [19.0.8.1.0] - 2026-11-30

- [Fixed] Product Cost (`standard_price`) changes now appear in chatter. Fields restricted only to `base.group_user` (all internal users) are no longer skipped, since internal notes are only visible to internal users. Fields restricted to any other group are still skipped.
- [Fixed] Non-stored fields with an inverse that the user writes directly (e.g. Cost on the product template form) are now logged on the record that was edited.
- [Changed] Decimal values are shown without trailing zeros (50 instead of 50.0).
- [Test] Product Cost test added; 9/9 tests pass on Odoo 19 Community with product installed.

## [19.0.8.0.0] - 2026-11-30

- [Changed] Technical name renamed from `global_system_audit` to `chatter_log`.
- [Added] `pre_init_hook` takes over an installed `global_system_audit`: audit history, reader group members and access rules move to `chatter_log`; the old module entry is removed.
- [Changed] Reader group renamed to "Chatter Log Reader"; internal model description "Chatter Log Event". Model `global.audit.log` kept for history.
- [Removed] Old 19.0.2.0.0 menu-removal migration (only applied to the old technical name).
- [Test] 8/8 tests pass on Odoo 19 Community on a fresh install and after switching over from `global_system_audit` with existing history.

## [19.0.7.0.0] - 2026-11-30

- [Fixed] Studio changes now reach the form chatter for all Odoo 19 record URLs: action paths (`/odoo/contacts/7`), model routes (`/odoo/res.partner/7`, `/odoo/m-model/7`), XML-id actions (`/odoo/action-sale.action_orders/7`) and numeric actions. Previously only `/odoo/action-<number>/<id>` was recognised.
- [Fixed] The form record open when Studio starts is remembered per browser tab (sessionStorage), so it is still known after Studio replaces the URL or reloads the page. Leaving the form outside Studio clears it.
- [Changed] Form model is sent as a hint; a hint that disagrees with the URL routes nowhere.
- [Changed] Studio view notes now show Field Added / Field Removed / Field Moved with field labels; the generic fallback says e.g. "Form view of Contact" instead of the technical view name.
- [Changed] Field creation notes show label, technical name, type and model; action/report notes show name changes. Technical "changed" lines are no longer listed on creation.
- [Test] Route resolution, view structure, HTTP Studio-save and headless Chrome tests added; 8/8 pass on Odoo 19 Community. Enterprise Studio UI not tested.

## [19.0.6.0.0] - 2026-11-30

- [Changed] Add same-tab form-path header for backend RPCs and resolve supported numeric form routes with access checks.
- [Changed] Route report and window action changes to eligible form chatter.
- [Docs] Document unsupported routes and proposed tests. Enterprise runtime not verified.

# 19.0.5.0.0 — 2026-11-30

- [Changed] Rename display name to Chatter Log; retain technical addon identity for upgrades.
- [Fixed] Render supported relation names, selection labels and readable business values in notes.
- [Security] Exclude sensitive, group-restricted and selected internal fields from new audit snapshots and notes.
- [Fixed] Suppress custom token-only and unchanged business writes.
- [Test] Add proposed Odoo regression tests for relation names, no-op updates and sensitive field filtering.
- [Docs] Document value formatting, security tradeoffs and remaining limitations. Runtime verification pending.

# 19.0.4.0.0 — 2026-11-30

- [Fixed] Compare effective QWeb templates for readable text and label changes.
- [Fixed] Suppress backup-view and unchanged effective-template chatter notes.
- [Changed] Use concise report layout fallback; no technical view identifier in report chatter.
- Runtime verification pending.

# 19.0.3.0.0 — 2026-11-30

- [Changed] Compact chatter notes; semantic comparison of supported Studio view attributes.
- [Fixed] Suppress raw architecture field labels in chatter.
- Static checks only; Studio runtime not verified.

# Changelog

## [19.0.2.0.0] - 2026-11-30
### Changed
- Removed audit menus and app visibility; retained internal history.
- Added readable chatter labels and best-effort Studio form routing for menus, fields and views.
- Suppressed custom detail lines for normally native-tracked fields.
### Migration
- Upgrade removes legacy menus without removing audit history.
### Verification
- Static checks only; runtime not verified.

## [19.0.1.0.0] - Date not verified
- Baseline: ORM capture, central audit menu, restricted log and source chatter summaries.
