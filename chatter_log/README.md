# Chatter Log

| Item | Value |
|---|---|
| Odoo | 19 |
| Version | 19.0.11.0.0 |
| Technical addon name | `chatter_log` (was `global_system_audit`) |
| Author | Softeko_Lamia |
| Documentation updated | 2026-11-30 |
| Verification | 19.0.8.0.0: 8 Odoo tests pass on Odoo 19 Community (fresh install and switch-over from `global_system_audit`); Enterprise Studio UI not available |

## Install / upgrade

New database: copy `chatter_log` into the addons path, restart Odoo, Update Apps List,
install **Chatter Log**.

Database that already has `global_system_audit` installed:
1. Back up the database.
2. Remove the `global_system_audit` folder from the addons path and add `chatter_log`.
   Do not keep both folders installed at the same time.
3. Restart Odoo and install: `-i chatter_log -d DATABASE` (or Apps > Update Apps List >
   install Chatter Log). A warning that `global_system_audit` is not installable on that
   first start is expected.
4. Hard-refresh the browser (Ctrl+Shift+R).

On install, `chatter_log` takes over the old addon's records: internal audit history,
the reader group (now "Chatter Log Reader") with its members, and access rules. The old
module entry is removed from Apps. Existing chatter notes are not touched. The internal
model stays `global.audit.log` so its table and history are kept.

## Behavior
The base ORM hooks capture eligible create/write/unlink calls into a restricted internal audit model. Existing business records with mail.thread receive readable operation and field labels. Supported unrestricted scalar and relational changes show readable values; sensitive and group-restricted fields are excluded. Native tracked fields are skipped in the custom update summary when native tracking is enabled. Archive/unarchive has a dedicated heading. Technical menu, view and field changes attempt to route to the current Studio form's chatter using the HTTP Referer path `/odoo/action-ID/RECORD-ID/studio`, resolving the action model and checking administrator and record access. Menu name, sequence and parent label are displayed. Sequence is not a visual ordinal. View notes compare supported named XML targets and attribute instructions (string, invisible, required, readonly). Unsupported edits use a short generic View Updated note. Field defaults come from model metadata, not the fully combined inherited view; previous effective labels can differ. Repeated field occurrences and complex XPath selectors are not reliably resolved. Field movement/add/remove is not classified reliably. Raw XML is not published. Other technical changes remain in the restricted internal log only. No active form, missing referrer, insufficient rights, no chatter or deleted record means no visible source chatter. Historical internal logs are retained; they are not replayed. No direct SQL or server file tracking. The source chatter is not a tamper-proof audit trail.

## Technical files
- `models/base.py`: capture, classification, routing and escaped HTML messages.
- `models/audit_log.py`: restricted internal history.
- `hooks.py`: takeover of a database that has `global_system_audit` installed.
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
- Display name is Chatter Log. Since 19.0.8.0.0 the technical name is `chatter_log`; see Install / upgrade for the switch-over.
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

## 19.0.7.0.0 — Studio changes in chatter

Documentation updated: 2026-11-30.

How it works: when a saved form record is open (for example a Product or Contact),
the browser remembers that record for the current tab. When you enter Studio from
that form, every Studio save request carries the record's URL and model. The server
resolves it, checks that you are a Settings administrator with read and write access,
and posts an internal note in that record's chatter.

Supported record URLs: `/odoo/<action path>/<id>`, `/odoo/<model.name>/<id>`,
`/odoo/m-<model>/<id>`, `/odoo/action-<module.xmlid>/<id>`, `/odoo/action-<id>/<id>`,
including nested breadcrumbs and a trailing `/studio`.

Notes posted for Studio work: Field Added / Removed / Moved, Field Label Changed,
Visibility / Required / Readonly Changed, New Field Created (label, name, type, model),
Menu Created / Label / Position changed, report text and label changes, and a short
"View Updated: Form view of <model>" when the change cannot be classified.

Not routed (no note): Studio opened from a list, kanban or the home menu without a
saved record open first; unsaved (new) records; models without chatter; users who are
not Settings administrators. Changes are posted on the record you came from, which is
an anchor for the note, not a claim that the change only affects that record.

Upgrade: `-u chatter_log`, then hard-refresh the browser (Ctrl+Shift+R) so the
new JavaScript asset loads.

Proposed test: open a saved Contact (`/odoo/contacts/<id>`), enter Studio, add a field,
rename a label, hide a field, close Studio, and check the Contact chatter. Repeat from a
Product and a Sales Order. Open Studio from a list view: expect no note.

Verified 2026-11-30 on Odoo 19.0 Community (`--test-tags /chatter_log`, 8 tests,
0 failures): URL route resolution, Studio-style view and menu RPC writes posting to the
contact chatter, backend asset bundle build, and a headless Chrome test confirming the
form context survives a Studio URL and is cleared outside Studio. Enterprise Studio itself
was not available; its exact URL and save requests should be confirmed with the test above.

## 19.0.8.1.0 — Cost and internal-user fields

Documentation updated: 2026-11-30. Product Cost now shows in chatter, e.g.
"Cost: 50 → 75.25". Fields whose only access group is Internal User
(`base.group_user`) are logged, because chatter internal notes are visible only to
internal users. Fields limited to other groups (for example manager-only fields) are
still not published. On the product template form, Cost is written through the
variant; the note appears on the template chatter that you are looking at (the variant
record also keeps its own note). Values are numbers without currency symbols.

## 19.0.9.0.0 — Customization Log (per model)

Documentation updated: 2026-11-30.

Every customization is now recorded per model, wherever it was made:

| Where the change was made | Customization Log of the model | Chatter of the form |
|---|---|---|
| Studio opened from a saved form | yes | yes (that record) |
| Studio opened from a list, kanban or home menu | yes | no (no record) |
| Settings > Technical (views, fields, menus, actions, reports, access rights, record rules, automations, server actions) | yes | no |
| Business values (Cost, Name, Taxes...) from form, list, mass edit or import | no | yes (each record) |

Open a log: gear menu (⚙) > **Customization Log** on any form, list or kanban view
(Settings administrators only), or Settings > Technical > **Customization Logs** in
debug mode. Changes without a model (for example an app root menu) go to the
**General** log.

What a note shows: who and when (chatter author and date), what changed, e.g.
"New Field Created — x_customer_code: Field Label: Customer Code, Field Type: Text",
"View: List view of Contact — Field Added: Customer No.", "Access Rights Created".
Domains, Python code, contexts and other expressions are never shown.

Limits: only changes through the Odoo ORM are captured (not direct SQL or module
file edits; module install/upgrade is ignored on purpose). Studio report changes are
matched to a model by report template name; unmatched ones go to General. The log is
an internal record, not a tamper-proof audit trail.

## 19.0.10.0.0 — Report name and previous / new code

Documentation updated: 2026-12-01.

Customization Log notes (Settings administrators and Chatter Log Readers only) now show:
- **Which report or view**: "Report: Quotation / Order (sale.report_saleorder)" or
  "View: List view of Contact".
- **Readable summary**: e.g. "Report Label Changed: Access Rights → Permissions",
  "Field Added: Customer No.".
- **Previous → new code** as a diff (`-` removed line, `+` added line) for: view
  architecture (the Studio XML), the effective report template, server action Python
  code, domains, contexts, field compute/depends/related, report file name and help.
- **Attachments**: full previous and new code files (`..._previous.xml`, `..._new.xml`),
  also when the diff is longer than 150 lines and is cut in the note.

Form chatter shows the summary and the report/view name only, with a pointer to the
Customization Log. Code can contain secrets (for example keys in server actions) and
form chatter is readable by everyone who can open the record.

## 19.0.11.0.0 — Clear customization notes

Documentation updated: 2026-12-02. A customization note now always answers which view
or report (with technical ID), what changed (summary, property values, and in the
Customization Log the previous/new code), and who and how ("By Administrator (admin) via
Studio"). Saves that change nothing are no longer posted.

Old vague notes from earlier versions can be removed in `odoo shell`:
`env['mail.message'].search([('model', '=', 'chatter.log.model'), ('body', 'ilike', 'View Updated:</strong>')]).unlink(); env.cr.commit()`
