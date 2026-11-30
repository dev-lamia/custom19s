# Chatter Log

| Item | Value |
|---|---|
| Odoo | 19 |
| Version | 19.0.5.0.0 |
| Technical addon name | `global_system_audit` |
| Author | Softeko_Lamia |
| Documentation updated | 2026-11-30 |
| Verification | Static checks only; Enterprise Studio runtime not verified |

## Install / upgrade
Replace the existing addon directory, restart Odoo, and upgrade `global_system_audit` (`-u global_system_audit -d DATABASE`). The upgrade migration removes the old audit menus. Existing hidden audit records remain. No new app or dashboard is exposed.

## Behavior
The base ORM hooks capture eligible create/write/unlink calls into a restricted internal audit model. Existing business records with mail.thread receive readable operation and field labels. Supported unrestricted scalar and relational changes show readable values; sensitive and group-restricted fields are excluded. Native tracked fields are skipped in the custom update summary when native tracking is enabled. Archive/unarchive has a dedicated heading. Technical menu, view and field changes attempt to route to the current Studio form's chatter using the HTTP Referer path `/odoo/action-ID/RECORD-ID/studio`, resolving the action model and checking administrator and record access. Menu name, sequence and parent label are displayed. Sequence is not a visual ordinal. View notes compare supported named XML targets and attribute instructions (string, invisible, required, readonly). Unsupported edits use a short generic View Updated note. Field defaults come from model metadata, not the fully combined inherited view; previous effective labels can differ. Repeated field occurrences and complex XPath selectors are not reliably resolved. Field movement/add/remove is not classified reliably. Raw XML is not published. Other technical changes remain in the restricted internal log only. No active form, missing referrer, insufficient rights, no chatter or deleted record means no visible source chatter. Historical internal logs are retained; they are not replayed. No direct SQL or server file tracking. The source chatter is not a tamper-proof audit trail.

## Technical files
- `models/base.py`: capture, classification, routing and escaped HTML messages.
- `models/audit_log.py`: restricted internal history.
- `migrations/19.0.2.0.0/pre-migrate.py`: remove previous menu entries.
- `security/`: prior read-only audit group retained for internal records.

## Proposed QA
1. Upgrade existing database; verify System Audit menus are absent.
2. Open an existing product as Settings administrator, enter Studio, swap menus, Confirm, exit Studio and reload product. Expect Menu Position Changed if the save request has the supported referrer and uses ORM write.
3. Rename a menu; expect Menu Label Changed with old/new names.
4. Archive/unarchive a partner; check its chatter and internal audit entry.
5. Verify normal tracked field updates are not duplicated; restricted values are not exposed.
6. Test Studio with no active record, alternate URL, bulk writes and multiple companies; verify no messages are misrouted.
7. Benchmark imports and verify rollback behavior on a development database.

Runtime test not performed. Enterprise Studio source and live database were unavailable. Browser referrer routing is best effort, not guaranteed for all Studio routes. Global interception may miss overrides that bypass base ORM hooks.

## Report tracking (19.0.4.0.0)
Effective QWeb architecture is compared before and after supported create/write operations. Text changes show short old/new text; field expressions are withheld. Backup views and unchanged resolved templates do not produce chatter notes. Complex changes use Report Layout Changed; unresolved templates use Report Updated. All QWeb views are treated as report-like templates, not only registered reports. Notes use existing Studio record routing; no extra menu. Multiple distinct writes may still produce multiple notes. Static literal template text is visible to readers of the target chatter; do not embed secrets in templates. Runtime Studio tests are pending. Documentation updated: 2026-11-30.

## Readable business values (19.0.5.0.0)
- Display name is Chatter Log; technical addon name remains `global_system_audit` to preserve installed database identity and XML IDs.
- Many2one, Many2many and One2many membership snapshots store related IDs and display names under actor read permissions; notes show names, not IDs. Example: Sales Taxes: 15% → 3% (actual names depend on tax configuration).
- Selection labels, character/text, plain text extracted from HTML, numeric and monetary values are supported. Monetary values are numeric, without automatic currency formatting. Notes truncate long strings and relation lists.
- Binary content is never retained; only attachment presence changes are detected. Replacing one nonempty binary with another is not detected. Child-record field updates without membership changes are not guaranteed to appear in parent chatter.
- Token/password/secret fields, group-restricted fields and selected internal fields are skipped. A token-only write does not create a custom note. Name-based filtering is not a universal sensitive-data classifier. Notes may disclose values or related record names to other users who can read the source chatter; review record rules and sensitive custom fields before deployment. Internal history remains restricted but earlier logs are not purged.
- No-op snapshots and native-tracking suppression reduce duplicates; distinct or nested ORM writes can still produce multiple messages. Existing notes remain unchanged.
- Studio/menu/report tracking and its existing routing limitations are retained.

### Proposed regression checks
Change product Sales Taxes from one tax to another; check actual tax display names. Repeat the same tax assignment; expect no custom change note. Clear taxes; expect None. Send quotation; expect no custom Security Token note. Repeat Studio label and report edit tests. Test restricted users and cross-company related records. Odoo runtime tests are included but not executed here.

## 19.0.6.0.0 — Form routing

Documentation updated: 2026-11-30. The backend asset `static/src/js/form_context.js`
adds the current tab's Odoo form path to same-origin POST RPC requests. The backend
resolves numeric action/record routes, validates administrator access and target
read/write access, and posts supported Studio menu, view, field and action changes
as internal notes. Referrer remains a fallback. Existing business record tracking
continues on the changed record. No additional menu is created.

Limitations: this is not universal active-form detection. Named action URLs,
list-only Studio sessions, unsaved records, report editors that replace the form
URL, unsupported request transports and non-administrator Studio users may not
resolve a target. Cross-record business updates are not automatically redirected
because doing so could disclose restricted information. Related-record values
and report literals require review of chatter audience permissions. Direct SQL,
file changes and operations bypassing the base ORM hooks remain outside coverage.
Multiple writes may create multiple notes. Enterprise runtime not verified.

Proposed test: open a saved Product from a numeric action route, enter Studio,
swap two menus and confirm. Inspect the request header and check Product chatter
after leaving Studio. Repeat with rename, another browser tab, a non-admin user,
Sales Taxes and report labels. Ensure no note is routed to an unrelated record.
