# Changelog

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
