# AI Assistant

## [19.0.14.0.5] - 2026-12-10

### Fixed
- [2026-12-10] Use Odoo 19 `user.isSystem` instead of the removed `session.is_system` property for administrator systray visibility; add explicit session flag and accessible AI Assistant button.
### Added
- [2026-12-10] AI Assistant Access group for internal users, checked on the backend as well as the frontend. Existing model ACLs remain unchanged.
### Documentation
- [2026-12-10] Document user activation, data access limitations and proposed runtime checks. Static checks only.

## [19.0.14.0.4] - 2026-12-10

### Fixed
- [2026-12-10] Separate the date filter name from the searchable datetime field in `views/audit_views.xml`; activate `search_default_filter_event_date` instead of assigning integer 1 to `event_date`. Preserve the native current-year filter. Static validation only; Odoo runtime not tested.


## [19.0.14.0.3] — 2026-12-10

- [Fixed] [2026-12-10] Package addon files with readable Unix mode 0644 and directories with 0755.
- [Changed] [2026-12-10] Enable Apps listing via application=True; explicitly disable auto-install. Existing menu and business logic unchanged.
- [Docs] [2026-12-10] Document file permission recovery and Apps List refresh. Runtime not tested.

## [19.0.14.0.2] — 2026-12-10

- [Changed] Technical addon name from `chatter_log` to `ai_assistant`; update asset paths, OWL templates, service/storage namespaces and qualified XML ID references.
- [Migration] Supply early rename script using official Odoo upgrade-util and block accidental parallel install when old module is installed. ORM model and local XML ID names preserved.
- [Docs] Document fresh install and existing database migration; runtime migration not tested.

# Calendar-year retention update

## [19.0.14.0.1] — 2026-12-10

- [Update] Rename the module display name to AI Assistant; technical name, menus and functionality unchanged.

## [19.0.13.0.3] - 2026-12-10 (source update; deployment not verified)

### [Added]
- [2026-12-10] Daily scheduled cleanup of central audit records dated before January 1 Asia/Dhaka, using indexed UTC event timestamps and ORM batches of 500 (`models/audit_log.py`, `data/audit_retention_cron.xml`).
- [2026-12-10] Default native current-year search and year/month/week grouping (`views/audit_views.xml`).
- [2026-12-10] Proposed boundary and business-record preservation tests (`tests/test_retention.py`); Odoo runtime not executed.

### [Compatibility]
- [2026-12-10] Existing schema upgrade guard and Settings-only menu preserved. No historical backfill or purge of ordinary business chatter. First eligible cron permanently deletes previous-year central audit logs; backup recommended.

### [Docs]
- [2026-12-10] Documented retention timezone, scheduler timing, scope, and limitations in README.

# Upgrade schema guard hotfix

## [19.0.13.0.2] - 2026-12-10

### [Changed]
- [2026-12-10] Move System Audit under Settings → Technical; preserve the existing menu XML ID and admin restriction. No audit logic changes. Runtime verification pending.

## [19.0.13.0.1] - 2026-12-10 (source update; deployment not verified)

- [Fixed] [2026-12-10] Prevent audit INSERTs before all stored `global.audit.log` columns exist, including `affected_model`. Apply the schema guard to ORM and activity capture.
- [Compatibility] [2026-12-10] Let Odoo manage schema migration; no manual DDL or historical log deletion. Capture is temporarily skipped while storage is incomplete.
- [Test] [2026-12-10] Add proposed regression tests for missing columns/table, install mode and resumed logging. Runtime execution not performed.

# Dedicated audit extension

## [19.0.13.0.0] - 2026-12-10 (source update; deployment not verified)

- [Changed] Route new custom audit history to dedicated list/search/form views instead of chatter.
- [Added] Store colored code diff and previous/new snapshots, source and view metadata.
- [Added] Credential acceptance and explicit logout events; best-effort client view and RPC telemetry.
- [Security] Restrict central audit access to system administrators; no raw search operands collected.
- [Compatibility] Existing historical chatter remains; runtime and old chatter-specific tests not verified.

## Previous documentation and release evidence

# Changelog — Chatter Log (`chatter_log`)

All notable **documented** module revisions are listed newest first, using a [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)-inspired structure. The **current source baseline** is the uploaded addon with `__manifest__.py` version `19.0.12.0.0`.

## Evidence and dating policy

- **Current implementation evidence:** the Python, XML, JavaScript, manifest, security and test files actually supplied in this ZIP were statically reviewed on **2026-12-10**. Source review verifies code presence and design, **not successful execution** on a server.
- **Historical release evidence:** release dates and earlier test pass counts come from the existing `CHANGELOG.md` / `README.md` shipped in the uploaded ZIP. These are documented historical claims. A Git history, signed release artifact, build logs, Odoo Enterprise Studio runtime and live database were **not supplied for independent verification**.
- **Release date versus documentation date:** **2026-12-10** below identifies **documentation edits only**. It is **not** a new executable release date, nor the implementation date of any pre-existing functionality. Historical release dates are reproduced only where the supplied documentation stated them. Release `19.0.1.0.0` has **Date: Not verified**.
- **Runtime testing in this documentation pass:** **Not performed**. References to older `N/N tests pass` are preserved as historical statements and are **not** claimed to be newly executed.
- **Breaking-change discipline:** No Python, XML, JS, manifest, security, test or hook code was edited in this documentation update. The installed version remains **19.0.12.0.0**.

## [Unreleased] — Documentation update 2026-12-10

### [Docs]

- **[2026-12-10]** Expanded `README.md` into a developer handover reference covering business purpose, role-specific usage, current feature inventory, end-to-end business and Studio workflows, UI navigation, conditions, field filtering, input/output mapping, retention/security boundaries and installation.
- **[2026-12-10]** Added complete, code-grounded tables for business-vs-technical audit destinations, model-to-Customization Log resolution, actor and value snapshot behavior, security ACLs, code comparison, configuration constants, source methods and tests.
- **[2026-12-10]** Documented detailed Studio per-tab storage lifecycle, `X-Chatter-*` HTTP headers, supported `/odoo`/`/scoped_app` route patterns, administrator/access checks, and why unsupported or conflicting context results in no source-form note.
- **[2026-12-10]** Documented XML view field-added/removed/moved classification, QWeb report label/text comparison, report-name identification through template inheritance and `t-call`, code snapshot/diff behavior, 150-row display limit and attachment creation.
- **[2026-12-10]** Clarified known limits: name-based secret exclusions are incomplete, source snapshots can be omitted on read failure, there is no universal SQL/filesystem capture, technical report matching is heuristic, and Customization Log code attachments can contain confidential source.
- **[2026-12-10]** Reconciled historical README statements with the actual supplied **19.0.12.0.0** code. Earlier limitations such as “list Studio has no model log” and “code is never shown” are historical, not current; full source appears **only in access-restricted Customization Logs**, not on normal form chatter.
- **[2026-12-10]** Added a source-derived inventory of all **16 present test methods** and **22 proposed manual QA cases**. Distinguished prior changelog pass claims from tests actually executed in this documentation pass.
- **[2026-12-10]** Added this version/date provenance section and technical references for historical changes; separated the current code baseline from the historical implementation timeline.

### [Changed]

- **[2026-12-10] Documentation only:** Updated `README.md` and `CHANGELOG.md`; **no runtime code, business workflow, views, ACL, dependencies, assets, manifest version or tests were changed**.

## [19.0.12.0.0] — 2026-12-02

**Evidence:** Date, feature statements and test results are explicitly recorded in the pre-existing `CHANGELOG.md`. The implementation can be located in the current source files listed below. The original test claims were **not rerun** for the documentation update.

### [Changed]

- **[2026-12-02]** Customization Log code changes use a GitHub-style diff display with old/new line numbers, red removed lines, green added lines, blue hunk headers, three context lines and added/removed counts. Source: `models/code_diff.py:diff_rows`, `diff_html`, `counts_html`; `models/base.py:_global_audit_code_body`.
- **[2026-12-02]** Customization note layout separates report/template or view identity and technical ID, a list of readable changes, “By … via …” origin, then any code comparison. Source: `models/base.py:_global_audit_emit`, `_global_audit_source_line`.
- **[2026-12-02]** Hide generated `gen_key.*` view identifiers from the note heading. Source: `models/base.py:_global_audit_view_identity`.

### [Fixed]

- **[2026-12-02]** Resolve a Studio report copy to its owning report through the QWeb `t-call` chain, including documents where the copied template has a different name. Source: `models/base.py:_global_audit_report_record`.
- **[2026-12-02]** Eliminate duplicate code comparisons/attachments when the copied template XML and effective template produce the same old/new pair. Attachment names now use `previous_` and `new_` prefixes. Source: `models/base.py:_global_audit_unique_code`, `_global_audit_attach_code`.

### [Test]

- **[2026-12-02] Historical claim:** existing changelog states **16/16 tests passed on Odoo 19 Community** and rendering was inspected in headless Chrome. The included test source is `tests/test_audit.py` and `tests/test_studio_http.py`; no new run logs are available in this ZIP.

## [19.0.11.0.0] — 2026-12-02

### [Fixed]

- **[2026-12-02]** Prevent identical Studio view XML saves and bookkeeping-only updates from generating vague “View Updated” customization notes. View noise field list includes `arch_updated`, `arch_prev`, `arch_fs`, `arch_base`, etc. Source: `models/base.py:write`, `VIEW_NOISE_FIELDS`, `_global_audit_emit`.
- **[2026-12-02]** Report actual view metadata changes such as name, priority/sequence, groups and active state as readable old/new values where these fields are eligible. Source: `models/base.py:_global_audit_snapshot`, `_global_audit_line`, `write`.

### [Added]

- **[2026-12-02]** Include who made a customization and how it was initiated: Studio path, web client and Referer, Import, or server code (script/scheduled action/automation). Source: `models/base.py:_global_audit_source`, `_global_audit_source_line`.
- **[2026-12-02]** Show the technical identifier of views when available, and use **View XML Changed** when XML genuinely differs but the semantic classifier cannot name the edit. Source: `models/base.py:_global_audit_view_identity`, `_global_audit_emit`; `models/view_diff.py`.

### [Test]

- **[2026-12-02] Historical claim:** **15/15 Odoo 19 Community tests passed**, as stated in the prior changelog; not rerun here.

## [19.0.10.0.0] — 2026-12-01

### [Added]

- **[2026-12-01]** Identify the report action and `report_name` associated with QWeb templates using inheritance/template lookups, including `_document` patterns. Source: `models/base.py:_global_audit_report_record`.
- **[2026-12-01]** Capture old/new code-like strings for views (`arch_db`), effective report XML, server action Python (`code`), domains, contexts, compute/depends/related, print report filenames and help text. Source: `models/base.py:CODE_FIELD_NAMES`, `_global_audit_code_snapshot`, `_global_audit_code_changes`.
- **[2026-12-01]** Show readable unified source differences and attach prior/new full text to the **Customization Log** message. The visible comparison is capped at 150 diff rows. Source: `models/code_diff.py`, `models/base.py:_global_audit_code_body`, `_global_audit_attach_code`.

### [Changed]

- **[2026-12-01]** Keep the normal source business form chatter concise: readable summary, identity and link instruction pointing to the model Customization Log; do not copy full source code to the business record. Source: `models/base.py:_global_audit_emit`.

### [Fixed]

- **[2026-12-01]** Preserve code-only technical writes, such as changing only a server action's Python `code`, when general business-value snapshots show no ordinary visible field change. Source: `models/base.py:write`, `_global_audit_code_changes`.

### [Test]

- **[2026-12-01] Historical claim:** **14/14 tests passed** on Odoo 19 Community including report and server-action code diffs; not rerun here.

## [19.0.9.0.0] — 2026-11-30

### [Added]

- **[2026-11-30]** Introduced a permanent per-model Customization Log model, `chatter.log.model`, carrying `mail.thread` notes for changes to supported views, fields/selections, menus, window actions, reports, server actions, automations, model access rights and record rules. The log records changes made from Studio, Settings > Technical or ORM server code. Source: `models/model_log.py`, `models/base.py:CUSTOMIZATION_MODELS`, `_global_audit_affected_model`.
- **[2026-11-30]** Added model-less **General** log for menu/root customizations and other supported changes that cannot be associated with a model. Source: `models/model_log.py:_get_for_model`, `models/base.py:_global_audit_affected_model`.
- **[2026-11-30]** Added a Settings-administrator gear/cog-menu item in supported form/list/kanban views and an administration-only technical menu/action for Customization Logs. Source: `static/src/js/customization_log_menu.js`, `static/src/xml/customization_log_menu.xml`, `views/model_log_views.xml`.

### [Changed]

- **[2026-11-30]** Studio same-origin POST requests identify Studio context using `X-Chatter-Studio` even when no saved source form exists, allowing model-level logging from list/kanban. Source: `static/src/js/form_context.js`.
- **[2026-11-30]** Customization summaries render eligible technical labels/names/types and filled-in creation values while hiding domain/code/context expressions from **readable summaries**. Source: `models/base.py:TECH_VALUE_TYPES`, `TECH_HIDDEN_PARTS`, `_global_audit_tech_visible`, `_global_audit_has_value`.

### [Fixed]

- **[2026-11-30]** Reduce duplicate notes for a single Studio view save with nested view `write` handling. Source: `models/base.py:write` and context key `_global_audit_view_ids`.

### [Test]

- **[2026-11-30] Historical claim:** **12/12 tests passed**, including browser tests for the gear menu, Studio context and the legacy module switchover; not rerun here.

## [19.0.8.1.0] — 2026-11-30

### [Fixed]

- **[2026-11-30]** Stop filtering fields solely restricted to `base.group_user`, enabling internal-user-readable fields such as product template Cost (`standard_price`) to be captured. Fields restricted to other groups remain excluded. Source: `models/base.py:INTERNAL_ONLY_GROUPS`, `_global_audit_skip_field`.
- **[2026-11-30]** Permit an explicitly written non-stored field with an inverse, supporting visible change notes on the edited product template as well as normal underlying variant ORM effects where applicable. Source: `models/base.py:_global_audit_skip_field`.

### [Changed]

- **[2026-11-30]** Display floats without trailing zeros (`50` instead of `50.0`). Source: `models/base.py:_global_audit_line`.

### [Test]

- **[2026-11-30] Historical claim:** Product Cost test added; **9/9 tests passed** with the `product` addon present. Current code retains `test_product_cost_note` and skips that case if `product` is not installed.

## [19.0.8.0.0] — 2026-11-30

### [Changed]

- **[2026-11-30]** Changed the installable addon technical name from `global_system_audit` to `chatter_log`; renamed display label to Chatter Log and Reader group to Chatter Log Reader. The existing internal model **remains `global.audit.log`**. Source: `__manifest__.py`, `models/audit_log.py`, `security/security.xml`, `hooks.py`.

### [Added]

- **[2026-11-30]** Added `pre_init_hook` for a database that still has the installed legacy addon. It transfers legacy XML ID ownership to the new module and removes the old module entry so that internal history and group references can be retained. Source: `hooks.py:pre_init_hook`, `__manifest__.py`.

### [Removed]

- **[2026-11-30]** Removed the former `19.0.2.0.0` migration mechanism tied to the old technical addon name, according to historical release notes. No such separate migration script exists in the current ZIP.

### [Test]

- **[2026-11-30] Historical claim:** **8/8 tests passed** for fresh install and legacy switchover with existing history; not rerun here.

### [Migration / Compatibility]

- **[2026-11-30]** Existing DBs must avoid exposing both technical addon folders as separate installed modules during switchover. Back up before migration. The current hook is a real SQL migration path; it should be verified on a clone.

## [19.0.7.0.0] — 2026-11-30

### [Fixed]

- **[2026-11-30]** Expanded source-form resolution to numeric action routes, action XML IDs, named `path` routes and direct model routes, with optional trailing `/studio`; previously only a narrow numeric-action path was recognized. Source: `models/base.py:_global_audit_route_model`, `_global_audit_route_record`.
- **[2026-11-30]** Remember the pre-Studio saved form per browser tab with `sessionStorage`, so changing the browser URL while in Studio does not discard the form identity; leaving Studio/list/navigation clears stale form context. Source: `static/src/js/form_context.js`.

### [Changed]

- **[2026-11-30]** Attach a model hint to Studio requests; if it conflicts with the model resolved from the route, do not route the form note. Source: `static/src/js/form_context.js`, `models/base.py:_global_audit_route_record`.
- **[2026-11-30]** Add limited `Field Added`, `Field Removed` and `Field Moved` summaries for view instructions, using readable labels; fallback view name becomes more descriptive. Source: `models/view_diff.py:structure`, `semantic_changes`; `models/base.py:_global_audit_view_label`.
- **[2026-11-30]** Field creation notes show label/name/type/model when supported; action/report naming changes have readable values. Source: `models/base.py:_global_audit_title`, `_global_audit_field_type_label`, `_global_audit_line`.

### [Test]

- **[2026-11-30] Historical claim:** **8/8 tests passed** for route resolution, views, HTTP Studio-style saves and headless Chrome; actual Odoo Enterprise Studio UI was not tested in these notes.

## [19.0.6.0.0] — 2026-11-30

### [Changed]

- **[2026-11-30]** Added current-tab form-path and optional model headers on same-origin Studio POST requests, with server-side resolution and read/write access checks. Early support mainly covered numeric form URLs. Source: `static/src/js/form_context.js`, `models/base.py:_global_audit_studio_target`.
- **[2026-11-30]** Extended supported customization form-note routing to report and window-action edits. Current source handles supported technical models through `_global_audit_affected_model`.

### [Docs]

- **[2026-11-30]** Documented then-known unsupported route patterns and proposed Enterprise Studio tests. These older route limitations were changed in later versions and must not replace the current README scope.

### [Test]

- **[2026-11-30]** Historical release documentation stated Enterprise Studio runtime was **not verified** for that release.

## [19.0.5.0.0] — 2026-11-30

### [Changed]

- **[2026-11-30]** Display name became Chatter Log. At this historical point the addon still used the earlier technical identity; the technical rename occurred later in `19.0.8.0.0`.

### [Fixed]

- **[2026-11-30]** Use relation display names, selection labels and human-readable business scalar values rather than opaque IDs. Source in current version: `models/base.py:_global_audit_snapshot`, `_global_audit_line`.
- **[2026-11-30]** Suppress no-op or token-only custom business notes, and apply selected internal/group/sensitive field filtering. Source in current version: `models/base.py:_global_audit_skip_field`, `write`, `_global_audit_emit`.

### [Security]

- **[2026-11-30]** Reduce accidental publication of certain secret/group-limited fields. These checks are a best-effort field filter, not universal redaction of arbitrary custom fields or source-code attachments introduced later.

### [Docs / Test]

- **[2026-11-30]** Original notes included proposed relation/no-op/privacy tests and stated that runtime verification was pending at that historical stage.

## [19.0.4.0.0] — 2026-11-30

### [Fixed]

- **[2026-11-30]** Compare effective QWeb architectures to produce human-readable text/label report changes; suppress Studio backup view and unchanged effective-template chatter notes. Current source: `models/base.py:_global_audit_report_snapshot`, `_global_audit_report_notes`; `models/report_diff.py:report_changes`.

### [Changed]

- **[2026-11-30]** Use concise report-layout fallback for changes that cannot be safely expressed as a simple label/text comparison. Later versions added richer report identity and code diff details.

### [Test]

- **[2026-11-30]** Original changelog explicitly said runtime verification was pending for this release.

## [19.0.3.0.0] — 2026-11-30

### [Changed]

- **[2026-11-30]** Introduced compact chatter notes and conservative comparison of supported Studio view attribute instructions; current `models/view_diff.py` checks `string`, `invisible`, `required` and `readonly`.

### [Fixed]

- **[2026-11-30]** Suppressed raw architecture field labels from ordinary chatter, reducing confusing technical noise.

### [Test]

- **[2026-11-30]** Original release notes recorded static checks only; actual Studio runtime not verified at that point.

## [19.0.2.0.0] — 2026-11-30

### [Changed]

- **[2026-11-30]** Removed visible central audit menus/app visibility while retaining internal audit history, and added readable source chatter labels and best-effort Studio routing for fields, menus and views.
- **[2026-11-30]** Avoid duplicate custom update detail lines for normally native-tracked fields. Current descendant logic: `models/base.py:_global_audit_emit`.

### [Migration / Compatibility]

- **[2026-11-30]** Historical notes mention removal of old menus without deleting audit history. This earlier migration procedure is **not present** in the current `chatter_log` ZIP; the active takeover implementation is `hooks.py` from `19.0.8.0.0`.

### [Test]

- **[2026-11-30]** Original notes say static checks only; runtime not verified then.

## [19.0.1.0.0] — Date: Not verified

### [Baseline]

- **[Date: Not verified]** Earliest version identified in the supplied historical changelog: broad ORM interception, central internal event history, restricted read group and readable source-record chatter summaries.
- **[Date: Not verified]** The original ZIP provides **no primary dated release record** or Git commit for this baseline. Do not infer an implementation or release date from ZIP file modification timestamps.

---

## Verified current-source feature inventory (19.0.12.0.0)

This is a **baseline description of features currently present**, **not a claim that they were all added in release `19.0.12.0.0`**.

| Current feature | Present source | Runtime assertion status in this documentation update |
|---|---|---|
| Persistent ORM `create`, `write`, `unlink` interception with eligibility checks | `models/base.py:Base` | Static source verified; not rerun |
| Readable business chatter, archive/unarchive, native tracking suppression | `models/base.py:_global_audit_emit`, `_global_audit_title`, `_global_audit_line`, `write` | Static source verified; not rerun |
| Excluded sensitive names/field groups; no binary bytes; actor-readable relations | `models/base.py:_global_audit_skip_field`, `_global_audit_snapshot` | Static source verified; not independently audited on live permissions |
| Central `global.audit.log` model and actor/date/JSON details | `models/audit_log.py` | Static source verified |
| Per-model and General Customization Logs | `models/model_log.py`, `models/base.py:_global_audit_affected_model` | Static source verified |
| Administrator-only gear menu and technical log navigation | `static/src/js/customization_log_menu.js`, `views/model_log_views.xml` | Static source verified; prior browser tests claimed |
| Per-tab Studio form context, XHR/fetch headers and safe backend route checks | `static/src/js/form_context.js`, `models/base.py:_global_audit_studio_target` | Static source verified; prior simulated browser tests claimed |
| Field-added/removed/moved and supported view attribute comparison | `models/view_diff.py` | Static source verified |
| QWeb effective template comparison and owning report lookup | `models/report_diff.py`, `models/base.py:_global_audit_report_record` | Static source verified; prior tests claimed |
| Colored numbered diffs, counts, 150-row cutoff and source attachments | `models/code_diff.py`, `models/base.py:_global_audit_attach_code` | Static source verified; prior tests claimed |
| Security group, three ACL rows, no addon-defined record rules | `security/security.xml`, `security/ir.model.access.csv` | Static source verified |
| Legacy `global_system_audit` takeover | `hooks.py:pre_init_hook` | Static source verified; migration runtime not rerun |
| Six `TransactionCase` + ten `HttpCase` test methods | `tests/test_audit.py`, `tests/test_studio_http.py` | Test sources present; **not executed** in this documentation pass |

## Unverifiable history and unresolved integration assumptions

- A Git repository and commit graph were not provided; historical release notes cannot be independently tied to individual commits or signed tags. The date **2026-12-02** is an existing changelog assertion for the current version, **not independently corroborated**.
- The `19.0.1.0.0` baseline has **Date: Not verified**. Older and intermediate date entries were preserved from supplied documentation and not manufactured from ZIP timestamps.
- A real Odoo 19 Enterprise Studio server, Studio screen recordings and actual request traces were not supplied. Only the addon implementation and existing Community-style test sources are available; compatibility with every Enterprise Studio editing flow is **Not Verified**.
- Security of source-bearing attachments in a particular production deployment depends on effective Odoo ACL, attachment and mail rules plus installed addons; deployment-specific exposure is **Not Verified**.
- No live database migration, installation, throughput benchmark or fresh runtime test occurred on **2026-12-10**.

## Documentation-only file impact

| File | 2026-12-10 action | Code behavior |
|---|---|---|
| `README.md` | Rewritten/expanded to reflect all current-source features with workflow, architecture, detailed conditions and handover content | No executable behavior |
| `CHANGELOG.md` | Expanded with source references, date provenance, test evidence and historical/current separation | No executable behavior |
| All other files in source ZIP | Preserved byte-for-byte | No source logic, manifest, assets, configuration, security or test changes |

Read [README.md](README.md) for exact process flows, ACL detail, model/field mappings, tests and operational limitations. This changelog intentionally does not claim previously existing features were introduced on the documentation update date.

## [19.0.14.0.0] — 2026-12-10 (source update; runtime not verified)

- [Added] Consolidated the assistant UI and dynamic read-only LLM query engine into `chatter_log`.
- [Added] Validated ORM domain, grouping, counts, lists and numeric aggregations; native matching-record action and bounded chat context.
- [Security] System-admin access, no sudo in assistant queries, primary-company scope, visible stored field validation, sensitive field-name exclusions and administrator-opt-in business models.
- [Changed] Replaced the legacy hardcoded question adapters with local Ollama planning; no separate assistant module required.
- [Docs] Documented setup, migration and limitations. Calendar-year retention and existing audit views preserved.
