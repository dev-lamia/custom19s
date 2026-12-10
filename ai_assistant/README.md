# AI Assistant

Display name: **AI Assistant** | Technical module: `ai_assistant` | Version: `19.0.14.0.5`

## Chat box visibility fix (19.0.14.0.5 — 2026-12-10)

Odoo 19 moves `session.is_system` into `user.isSystem` and removes the original session property during user initialization. The systray now uses `user.isSystem` plus a dedicated `ai_assistant_enabled` session flag computed in `models/ir_http.py`. The root systray element is a list item and the button is labeled AI Assistant to distinguish it from Odoo's built-in AI.

Administrators retain access. To enable the chat for another internal user, grant **AI Assistant Access** in Settings > Users & Companies > Users > Access Rights (Extra Rights), save, and reload that user's web client. The RPC independently checks the same group policy; portal/public users are not authorized. Granting this group does not grant audit log or business model ACLs. The central `global.audit.log` ACL remains administrator-only; non-administrators need an independently authorized data source configured in `ODOO_AI_MODELS` or will receive a no-readable-data-source error. Do not grant Settings administrator rights solely to enable the chat. Ollama must still be configured for answers, not for opening the popup.

Upgrade the already installed `ai_assistant` module, restart as needed, and hard-refresh the browser. Verify the admin and an authorized internal user see the AI Assistant button, an unauthorized internal user does not, and a direct RPC from an unauthorized user fails. These are proposed runtime checks, not executed tests. Existing date-filter fix and retention remain unchanged.

## Packaging fix (19.0.14.0.4 — 2026-12-10)

ZIP files use Unix mode 0644 and directories 0755. The manifest sets application and installable to True, auto_install to False. This makes the module eligible for the Apps filter without adding a root menu. Existing deployments with unreadable files can run `docker exec -u root odoo19s-web chmod -R a+rX /mnt/extra-addons/ai_assistant`, restart Odoo and update Apps List. Existing module rename migration precautions below still apply. Runtime discovery not tested.

## Technical module rename (19.0.14.0.2 — 2026-12-10)

The addon directory and external-ID namespace are now `ai_assistant`. The ORM models (`global.audit.log`, `chatter.log.model`) and local XML ID names remain unchanged. The existing Settings menu, AI engine and retention logic are unchanged. Older sections below describe the pre-rename releases; their `chatter_log` commands and namespace are historical, not current installation instructions.

### Fresh database
Place `ai_assistant/` in the addons path, update Apps List and install `ai_assistant` (or use `-i ai_assistant`). Do not install both module names.

### Existing installed chatter_log database — migration required
1. Back up database and filestore; test on a restored staging copy. Stop Odoo workers and scheduled jobs.
2. Make Odoo's official upgrade-util available on the upgrade path (see https://www.odoo.com/documentation/19.0/developer/reference/upgrades/upgrade_utils.html). Check any custom addons depending on `chatter_log` and change their manifest dependencies and external ID references to `ai_assistant`.
3. Replace the old addon directory with `ai_assistant/`. Before updating Apps List or installing the new name, run the supplied early migration script with the official utility. Example (adapt paths and executable):

```bash
odoo -c /etc/odoo/odoo.conf -d DATABASE_NAME \
  --upgrade-path=/path/to/upgrade-util/src \
  --pre-upgrade-scripts=/mnt/extra-addons/ai_assistant/migration_tools/pre_rename.py \
  -u base,ai_assistant --stop-after-init
```

The script refuses an already registered target module rather than attempting a destructive merge. If that happens, restore the pre-rename backup and resolve the collision before retrying. Do not uninstall `chatter_log` to rename it: uninstall may delete audit records and metadata.
4. Verify module state, audit counts (taking the existing calendar-year purge into account), XML IDs, menu, permissions and AI chat on staging before production deployment. Restart and refresh browser assets. Migration and runtime have not been tested here.


# Dedicated System Audit — 19.0.13.0.3

Documentation updated: 2026-12-10. Source edited and statically checked; Odoo runtime not tested.

## Calendar-year retention — 19.0.13.0.3 (2026-12-10)

- Scope: `global.audit.log` only (central business changes, technical code snapshots, login/logout and observed web activities). Historical chatter on other models and business records are not purged.
- Retention is **January 1 through December 31**, not rolling 365 days. The cutoff is January 1 at 00:00 Asia/Dhaka, converted to naive UTC for the indexed `event_date` field. The strict `<` comparison preserves events exactly at the boundary. Missing timestamps are not deleted by this rule.
- First installation begins capture once the registry and audit schema are ready; no invented pre-install events or automatic historical reconstruction. Existing central logs in the current year are preserved on upgrade.
- `data/audit_retention_cron.xml` registers **System Audit: Calendar Year Cleanup**, active daily, initially due immediately after installation/upgrade that introduces it. The actual time depends on the scheduler; it is not guaranteed to run at midnight. With a running scheduler, prior-year logs are permanently removed on the first eligible run after rollover, in batches of 500, using Odoo 19 `_commit_progress`. Downtime or a large backlog can delay cleanup. The server does not restart on January 1.
- Default native date filter is current year (UI timezone); group by Year, Month, Week or Day. Set user timezone to Asia/Dhaka for consistent year boundaries. Existing saved favorites may override the default filter. Search remains editable. Null-dated records may be inspected by clearing the filter.
- The existing schema guard remains intact. Cleanup uses ORM unlink, elevated privileges only inside the private scheduled method, and suppresses audit recursion. No new columns or manual SQL are required. Back up or export required historical audit logs before upgrade: the first cron can permanently delete prior-year central history.
- Administrators may inspect or disable the cron in Settings → Technical → Scheduled Actions. Proposed Odoo tests in `tests/test_retention.py` cover the exact boundary and business record preservation; runtime not executed here.

## Upgrade hotfix — 2026-12-10

Version 19.0.13.0.1 checks the physical audit table through Odoo's `table_columns` helper before capturing ORM and session/client activity. A ready Python registry does not guarantee that newly declared database columns exist. If the table or any stored column is missing, audit capture is temporarily skipped, allowing the normal ORM upgrade to create the schema. No manual DDL, deletion, or audit history migration is performed. Capture resumes on subsequent calls after the schema is complete; skipped events are not backfilled. The schema check is uncached and adds a database metadata query per eligible operation. Runtime performance and compatibility with third-party permission overrides are not verified.

Back up the database, stop Odoo workers, replace the addon, and run `odoo -c /etc/odoo/odoo.conf -d DATABASE_NAME -u chatter_log --stop-after-init` (adapt executable and config path). Restart Odoo only after a successful upgrade. New proposed regression tests are in `tests/test_upgrade_guard.py`; they require an Odoo test database and were not executed here.

Open **Settings → Technical → System Audit → All Activity Logs** (system administrators only). Native search, custom filters, date grouping, user/model/operation/company grouping and favorites are provided. Open a record to see Overview, Code Diff, Previous Code, New Code and Technical Details. Existing GitHub-style XML/Python/domain renderer is reused; full before/after text is stored separately. New custom audit messages are no longer posted to chatter; standard Odoo chatter is unaffected. Existing historical chatter is retained, not migrated. The gear menu opens the affected model’s technical audit records.

Server ORM create/write/delete/archive tracking is retained. Credential acceptance and explicit logout are recorded, but credential acceptance is not proof of completed MFA. Client view and RPC activity is best-effort, marked Client Observed, with only search field/operator metadata (not operands). Client events may be lost or fabricated; not a security-grade record. Failed logins, session duration/expiry, all downloads, direct SQL/filesystem changes and exhaustive server/API read tracking are not implemented. Admin-only audit access is global across companies. Code snapshots may contain business-sensitive literals: restrict access and define a retention policy before deployment. Calendar-year retention is supplied as described above. Old tests expecting chatter notes need updating. Back up and test on staging before upgrading.

The following original documentation describes the previous 19.0.12.0.0 behavior, not the new audit presentation.

# Chatter Log — Odoo 19

> Record-level business change notes and model-level customization history for Odoo 19. This document describes **the source code supplied in this ZIP**, not features assumed to exist in every Odoo deployment.

## Module metadata and verification

| Information | Value |
|---|---|
| Module name | Chatter Log |
| Technical module | `chatter_log` |
| Former technical module | `global_system_audit` |
| Odoo target | 19, as indicated by the manifest version and Odoo 19 APIs |
| Module version | `19.0.12.0.0` (`__manifest__.py`) |
| Author | `Softeko_Lamia` |
| Category | `Customizations` |
| License | `LGPL-3` |
| Application | No (`application=False`) |
| Installable | Yes (`installable=True`) |
| Required modules | `base`, `mail`, `web` |
| Documentation updated | **2026-12-10** |
| Latest release date stated in the supplied changelog | **2026-12-02** for `19.0.12.0.0` (date not independently confirmed from Git/release records) |
| Documentation status | Entire supplied addon source and included tests reviewed statically; no Odoo instance or Enterprise Studio session was executed for this documentation update |
| Prior test evidence | Supplied `CHANGELOG.md` states **16/16 Odoo 19 Community tests passed** and headless Chrome rendering was checked for version `19.0.12.0.0`; this is a **previously documented claim**, not a new test result |

**Terminology:** A **business note** is a readable entry on the changed business record's chatter. A **Customization Log note** is an entry on the model's dedicated `chatter.log.model` record, where supported source/code diffs are shown. An **internal event** is a structured record in `global.audit.log`; these three outputs do not have identical contents or access rights.

## Table of contents

- [Overview and scope](#overview-and-scope)
- [Feature catalogue](#feature-catalogue)
- [Business workflows](#business-workflows)
- [User interface and navigation](#user-interface-and-navigation)
- [Conditions, validation and event matrix](#conditions-validation-and-event-matrix)
- [Business change tracking](#business-change-tracking)
- [Customization tracking and model resolution](#customization-tracking-and-model-resolution)
- [Studio form-context routing](#studio-form-context-routing)
- [View, report and code comparisons](#view-report-and-code-comparisons)
- [Data mapping and synchronization](#data-mapping-and-synchronization)
- [Configuration and operational settings](#configuration-and-operational-settings)
- [Technical architecture](#technical-architecture)
- [Data model and method reference](#data-model-and-method-reference)
- [Security and privacy](#security-and-privacy)
- [Installation, migration and upgrade](#installation-migration-and-upgrade)
- [Testing and QA checklist](#testing-and-qa-checklist)
- [Troubleshooting and limitations](#troubleshooting-and-limitations)
- [New developer quick start](#new-developer-quick-start)
- [Changelog and evidence](#changelog-and-evidence)

## Overview and scope

### The business problem

A standard Odoo chatter does not always provide a concise, readable note for every relevant ORM-created/updated/deleted business record, and a Studio/Technical customization is not naturally linked to a model-wide history. This addon adds an interception layer around Odoo's base `create`, `write` and `unlink` methods. It stores internal event details, posts supported business-value changes on the affected record's chatter, and sends changes to selected Odoo technical models to per-model **Customization Logs**. If Studio started from a saved business form and context can be safely resolved, a brief customization summary is also added to that form's chatter.

### Intended users and responsibilities

| User / role | Typical purpose | Access in this addon |
|---|---|---|
| Internal business user | Read eligible change notes on business records already accessible to them | Normal source-record rules and chatter visibility apply; no general Customization Log ACL is granted |
| Settings administrator (`base.group_system`) | Open the model's Customization Log, inspect customizations and investigate Studio changes | UI gear entry, technical menu and full Customization Log model ACL as defined in CSV; form routing also requires this group |
| Chatter Log Reader (`chatter_log.group_audit_reader`) | Inspect restricted internal history and model customization notes via an otherwise available route | Read-only ACL on `global.audit.log` and `chatter.log.model`; no built-in reader menu is supplied |
| Developer / maintainer | Trace ORM hooks, routing, XML comparisons, tests and migration behavior | Code-level access plus whatever normal Odoo permissions they possess |

The module **does not create** a customer-facing business menu, change sales/CRM/inventory workflows, or alter the meaning of a business document. All model-level notes and internal events are *audit-style descriptions*, not tamper-proof evidence, a replacement for access control, or a guarantee that every database modification is observed.

### What is in and out of scope

**Implemented in the supplied source:** selected `create`/`write`/`unlink` intercepts, archive/unarchive classification, readable field values, sensitive-field filtering, model-scoped technical logs, source-form routing for supported Studio saves, conservative XML/QWeb summaries, GitHub-style code diffs and prior/new source attachments, menu/navigation integration, and a one-time legacy-module takeover hook.

**Not implemented:** a settings wizard, retention policy, scheduled cleanup, export tool, universal database trigger, direct SQL detection, filesystem or Git change detection, automatic forensic integrity, universal Studio URL coverage, or retrospective replay of old `global.audit.log` records into the model's chatter.

## Feature catalogue

The table identifies every user-facing or operational feature implemented in this small addon; detailed conditions follow in later sections.

| Feature | Trigger and access | Main behavior | Source |
|---|---|---|---|
| Global business ORM history | Eligible ORM create/write/unlink on non-excluded persistent models | Creates `global.audit.log` event, including operation and filtered snapshots | `models/base.py:Base.create/write/unlink`, `_global_audit_emit` |
| Business record chatter | Eligible business record with `mail.thread` / `_message_log` | Readable create, update, delete-related and archive/unarchive summary; deleted record cannot receive a new note | `models/base.py:_global_audit_emit`, `_global_audit_line` |
| Readable relation and value rendering | When a field is snapshotted | Uses display names, selection labels, Yes/No, None, plain HTML text and shortened numeric/text output | `models/base.py:_global_audit_snapshot`, `_global_audit_line` |
| Sensitive data suppression | Snapshot and publication | Skips name-pattern secrets, selected internal fields, non-permitted group fields, binary bytes and technical code in business notes | `models/base.py:_global_audit_skip_field`, `_global_audit_snapshot` |
| No-op/duplicate reduction | `write` comparison and native-tracking checks | Ignores equal snapshots and selected duplicate native tracking; ignores view bookkeeping fields | `models/base.py:write`, `_global_audit_emit`, `VIEW_NOISE_FIELDS` |
| Customization Log per model | CRUD on models in `CUSTOMIZATION_MODELS` | Creates/reuses a `chatter.log.model` record, posts a model-wide customization note | `models/base.py:_global_audit_affected_model`, `models/model_log.py:_get_for_model` |
| General customization log | Technical customization with no associated model | Sends supported notes to a model-less record named `General` | `models/base.py:_global_audit_affected_model`, `models/model_log.py` |
| Gear-menu shortcut | Settings admin viewing supported form/list/kanban | Opens the current model's Customization Log | `static/src/js/customization_log_menu.js`, `static/src/xml/customization_log_menu.xml`, `models/model_log.py:action_open_for_model` |
| Technical Customization Logs menu | Settings admin in technical interface | List, search and read per-model logs | `views/model_log_views.xml`, `security/ir.model.access.csv` |
| Studio source-form context | Same-tab Studio, supported saved form and POST RPC | Adds request headers; backend may post a *summary* in source form chatter after administrator and record-access checks | `static/src/js/form_context.js`, `models/base.py:_global_audit_studio_target` |
| Studio view field/attribute summaries | Supported `ir.ui.view` XML changes | Classifies added/removed/moved fields and label/visibility/required/readonly changes | `models/view_diff.py:semantic_changes`, `models/base.py:_global_audit_view_notes` |
| QWeb/report summaries | Supported `ir.ui.view` QWeb modifications | Compares effective templates; attempts report association and short human-readable changes | `models/report_diff.py:report_changes`, `models/base.py:_global_audit_report_*` |
| Technical code diffs and attachments | Code-like values changed on a supported technical model | Shows old/new differences with line numbers and full attachments in the **Customization Log only** | `models/code_diff.py`, `models/base.py:_global_audit_code_*`, `_global_audit_attach_code` |
| Author and source attribution | Customization note generation | Adds actor and origin (Studio, web client, import or server code) | `models/base.py:_global_audit_source`, `_global_audit_source_line` |
| Upgrade from legacy addon | Install on database with installed `global_system_audit` | Transfers old module ownership of XML IDs; preserves legacy internal model/table and membership references | `hooks.py:pre_init_hook` |
| Automated regression test suite | Odoo test runner after installation | Business, RPC, view, report, code diff and headless browser scenarios | `tests/test_audit.py`, `tests/test_studio_http.py` |

### Expected results — examples grounded in the tests/code

| Action | Expected visible output or routing |
|---|---|
| Contact/partner tag changes | Old tag name → new tag name on partner chatter; repeating identical membership makes no additional custom change note |
| Product template Cost changes | `Cost: 0 → 50`, then `Cost: 50 → 75.25` when the `product` addon is installed and the test setup applies |
| Contact archived | `global.audit.log` record with `operation='archive'`; chatter heading indicates archived when the target supports chatter |
| Contact view attribute edited in Studio | E.g. `Field Label Changed` and `E-mail address` in source form chatter, provided form routing succeeds; also model Customization Log |
| Root menu renamed in Settings/Technical | `General` Customization Log note; no unsupported claim about a business form |
| Report template text changed | Named Report/Template header, semantic summary and supported XML diff/attachments on its model Customization Log |
| Server action `code` changed | Python Code old/new diff in restricted Customization Log; the full code is **not** copied into form chatter |

These are code-derived expectations. Historical executed-test assertions are distinguished from newly executed tests in the testing section.

## Business workflows

### A. Business record lifecycle

```mermaid
flowchart TD
    A[ORM create / write / unlink] --> B{Capture enabled?}
    B -- No --> C[Run normal Odoo operation only]
    B -- Yes --> D[Capture allowed field snapshot]
    D --> E[Call super ORM method]
    E --> F{Operation}
    F -- Create --> G[Snapshot explicit new fields]
    F -- Write --> H[Compare old vs new field values]
    F -- Unlink --> I[Use pre-delete snapshot]
    G --> J[Create internal audit event]
    H --> K{Real supported change?}
    K -- No --> L[Skip custom event/note]
    K -- Yes --> J
    I --> J
    J --> M{Eligible business record chatter?}
    M -- Yes, record exists --> N[Post readable note with filtered values]
    M -- No --> O[Keep internal event only]
    N --> P[Return normal Odoo result]
    O --> P
```

1. `_global_audit_enabled` checks install/internal state, registry readiness, persistent model status, exclusion prefixes and existence of `global.audit.log`.
2. `create` uses `@api.model_create_multi`, invokes `super().create(vals_list)` and snapshots fields explicitly supplied in each `vals` mapping. `write` snapshots each record before invoking `super().write(vals)`, then compares after-state values. `unlink` snapshots before deletion and logs after successful `super().unlink()`.
3. All captured events use the calling `env.user` as actor; the internal event is created with `sudo()` and an internal recursion guard. The event stores `details` as indented JSON; human-readable notes are generated separately.
4. For updates, equal old/new values are ignored. An `active` transition is labelled archive/unarchive. A record with mail chatter receives a filtered summary; if it has no chatter or is deleted, no new note can be put on that record. Core business operations still execute even if an eligible chatter note fails (the note attempt runs inside a savepoint).
5. Native `tracking=True` fields that Odoo is already tracking are usually omitted from the *custom* update summary unless they are relation/binary/HTML types or tracking is disabled. This suppresses some but not all duplicate notes.

**Important distinction:** `global.audit.log` creation is not wrapped in the same error-catching block as chatter publication; an unexpected error while creating the internal event can affect the enclosing ORM transaction. Log records are **not independent committed events**.

### B. Studio and Technical customization lifecycle

```mermaid
flowchart TD
    A[Technical model create/write/unlink] --> B[Capture safe values and code snapshots]
    B --> C[Resolve affected business model]
    C --> D{Affected model result}
    D -- Model name --> E[Find/create that model's Customization Log]
    D -- Empty string --> F[Find/create General log]
    D -- None --> G[No model log resolved]
    E --> H[Build customization note]
    F --> H
    G --> I[Internal audit event retained]
    H --> J[Semantic changes and optional code diff]
    J --> K[Post model Customization Log note]
    K --> L{Eligible source form in request?}
    L -- Yes, admin/access checks pass --> M[Post summary on source business form]
    L -- No --> N[No source-form note]
    M --> O[Finish]
    N --> O
```

**Where the change appears:**

| Entry point | Model Customization Log | Source business form chatter | Internal `global.audit.log` |
|---|---|---|---|
| Studio from a saved form with supported URL and authorized actor | Yes, if affected model resolves | Yes, if target supports chatter and access checks pass | Yes, if eligible ORM operation captured |
| Studio from list/kanban, without a saved form | Yes, if affected model resolves | No identified source record | Yes |
| Settings > Technical, web client | Yes, if affected model resolves | Only if an eligible valid form path happens to be provided; ordinary technical navigation does not automatically route to an unrelated record | Yes |
| Python server code / scheduled action | Yes, if affected model resolves | Normally no HTTP form request to resolve | Yes |
| Unsupported model-less QWeb change outside Studio | Not guaranteed: resolver may return `None` | Not guaranteed | Yes if eligible ORM operation captured |
| Change directly in SQL, file on disk or outside intercepted ORM | No guarantee | No guarantee | No guarantee |

The optional source business form acts as **context for where Studio was launched**; it is not proof that customization effects are confined to that one record.

## User interface and navigation

### User-visible entry points

1. **On a saved form, list or kanban view:** as Settings administrator, open the Odoo action/gear menu and choose **Customization Log**. The JavaScript checks `user.isSystem`, action type `ir.actions.act_window`, supported view type, a model name, and excludes a log screen linking to itself. The call `chatter.log.model.action_open_for_model(model_name)` returns a form action or `False`.
2. **Settings technical menu:** the addon creates `menu_chatter_log_model`, linked to `action_chatter_log_model`, under Odoo menu `base.menu_custom`. It shows list and form views of `chatter.log.model`, restricted to `base.group_system`. Exact displayed breadcrumb labels depend on the installed Odoo UI and debug mode.
3. **A regular business record:** the addon does not add a custom button; notes appear in the standard chatter only if the model already has chatter.
4. **Internal event history:** the addon retains the model `global.audit.log` but deliberately ships no active audit menu. `views/audit_views.xml` contains only `<odoo/>`.

### Customization Log screens and records

| XML identifier | Model / usage | Important UI behavior |
|---|---|---|
| `chatter_log_model_view_form` | `chatter.log.model` form | Read-only form (`create=0`, `edit=0`, `delete=0`) with `name`, `model_id`, `model` and `<chatter/>` |
| `chatter_log_model_view_list` | `chatter.log.model` list | Columns: Name, Technical Name, Last Change; list create/delete disabled |
| `chatter_log_model_view_search` | Search | Search by `name` and `model` |
| `action_chatter_log_model` | Window action | `res_model=chatter.log.model`, `view_mode=list,form` |
| `menu_chatter_log_model` | Technical menu | `parent=base.menu_custom`, `groups=base.group_system`, `sequence=200` |
| `chatter_log.CustomizationLogMenu` | Client component | Gear menu entry, icon and `openLog()` handler |

`_get_for_model` lazily creates the record on first supported customization or administrator menu request. `ir.model` is looked up by technical model name. The model has a uniqueness constraint on `model_id`; however a PostgreSQL unique constraint does **not** itself prohibit multiple rows with `model_id IS NULL`, so concurrent creation of the `General` record is an edge case to assess if it becomes relevant.

## Conditions, validation and event matrix

**Legend:** `Backend` = Python check that the addon executes; `UI` = browser view/menu condition; `DB` = database constraint; `Filter` = a logging choice, *not* an authorization system. Unless explicitly stated, these controls do not block the underlying business change.

| Feature / event | Trigger | Condition, validation or filter | If condition fails | Method / file | Layer |
|---|---|---|---|---|---|
| General capture | ORM create/write/unlink | Registry ready; not install mode; not internal recursion; persistent, auto-table model; not excluded prefix; internal log registered | Standard ORM continues without custom audit | `_global_audit_enabled` / `models/base.py` | Backend filter |
| Excluded models | Any ORM event | Prefixes include `global.audit.`, `chatter.log.`, `mail.`, `bus.`, `ir.attachment`, `ir.logging`, `ir.sessions`, `res.users.apikeys`, `auth.` | No custom audit for these models | `EXCLUDED_PREFIXES` | Filter |
| User data field | Snapshot | Stored field, or explicit write of nonstored field with inverse; not secret/group restricted/internal | Field not present in captured details or custom chatter | `_global_audit_skip_field` | Filter |
| Access-sensitive relation | Snapshot | Actor can read source and related records with regular access rights | Field omitted on exception; capture continues | `_global_audit_snapshot` | Backend |
| Password / token | Snapshot | Name must not contain protected fragments; config `value` always skipped; code and architecture fields excluded from regular snapshots | Field omitted | `_global_audit_skip_field` | Filter |
| Plain update | `write` after `super()` | Filtered before and after values differ, or supported code changed | No custom event/note from that record | `write` | Backend filter |
| Archive/unarchive | `write({'active': ...})` | `active` present in actual captured changes and old/new differ | Remains a normal write classification | `write` | Backend |
| Native tracked field | Business update note | `field.tracking`; model has chatter; tracking enabled; type not relation/binary/HTML | Custom per-field line suppressed; native Odoo tracking may still produce its own note | `_global_audit_emit` | Filter |
| View bookkeeping write | `ir.ui.view.write` | Only noise values (`arch_updated`, `arch_prev`, etc.) or identical effective `arch_db` | No meaningful view note | `write`, `VIEW_NOISE_FIELDS` | Backend filter |
| View nested write | `ir.ui.view.write` within an outer tracked write | Record IDs already recorded in `_global_audit_view_ids` | Inner write is not logged separately | `write` | Backend filter |
| Model log selection | Supported technical customization | `_global_audit_affected_model` yields registered model or `''` | `None` means no model log | `_global_audit_customization_log`, `_global_audit_affected_model` | Backend |
| Gear menu | Supported form/list/kanban `ir.actions.act_window` | `user.isSystem`, model available, not already on `chatter.log.model` | Menu item hidden | `CustomizationLogMenu.isDisplayed` / JS | UI |
| Open model log RPC | User invokes menu action | `has_group('base.group_system')` | Returns `False`, no log action | `action_open_for_model` / `models/model_log.py` | Backend authorization |
| Source-form customization note | Technical customization with form context | Settings admin; resolvable route; saved record exists; record supports chatter; actor has read **and write** access; noncontradictory model hint | No source-form note; model log can still receive one | `_global_audit_studio_target`, `_global_audit_route_record` | Backend authorization |
| Studio context headers | Browser POST request | Same-origin, Studio detected; optional remembered saved form | No extra headers; backend may use HTTP Referer fallback | `contextHeaders` / `form_context.js` | Client best effort |
| View semantic classification | `ir.ui.view` XML changed | Supported parseable XML and simple target/position/attribute structure | Generic XML/view summary or no semantic detail; code diff may remain | `semantic_changes` / `models/view_diff.py` | Parser |
| QWeb reporting | QWeb `ir.ui.view` change | Effective combined view resolves; not Studio backup; recognizable report association if possible | Fallback label or no Customization Log for unmatched non-Studio QWeb | `_global_audit_report_*` / `models/base.py` | Parser/filter |
| Code-diff publication | Supported customization code field changes | Non-equal code snapshots, supported technical target, log message created | No diff/attachments; business form only receives summary/pointer | `_global_audit_code_body`, `_global_audit_attach_code` | Backend publication |
| Model log uniqueness | New `chatter.log.model` | Unique `model_id` | Database rejects duplicate non-null model ID | `_model_unique` / `models/model_log.py` | DB |
| Legacy migration | New addon install | Old module entry exists and state is installed, to upgrade or to remove | Hook returns without takeover | `pre_init_hook` / `hooks.py` | Install-time SQL |

**What this addon does not validate:** business-specific mandatory fields, customer permissions, sales-order confirmation, purchase approvals, stock quantity, price approval, CRM workflow, or custom functional states. Those belong to the original Odoo modules and are not introduced here.

## Business change tracking

### Capture eligibility and exact field rules

`Base` extends Odoo's abstract `_inherit='base'`, so the hook is broad. The active-code filter rules are these, in order of practical importance:

- An event is ignored during module installation (`install_mode`), internal note creation (`_global_audit_internal`) and while the registry is not ready. Transient and non-`_auto` models are also ignored.
- Excluded model prefixes and internal/message/activity fields are ignored to reduce recursion/noise; the full constants live in the first 55 lines of `models/base.py`.
- A field is omitted if it is non-stored **except** when it was explicitly assigned and has an inverse method. This is why product template Cost can be tracked when directly written, provided `product` is installed.
- A field whose `groups` includes anything beyond `base.group_user` is omitted. Group filtering is based on field declarations; it is not a complete confidentiality scanner.
- Names containing `password`, `passwd`, `secret`, `token`, `api_key`, `apikey`, `credential`, `private_key`, `access_key`, `authorization`, `otp`, `session_id`, `csrf`, `signature` or `pin_code` are excluded. For `ir.config_parameter`, the field `value` is excluded. The exact field names `code`, `arch`, `arch_db` and `body_html` are also skipped from regular snapshots.
- A failed read or related-record lookup is silently skipped for that field. Snapshots of reference/relation fields run using the acting user's read access, not `sudo()`.

The `create` snapshot is based on keys supplied in `vals`, **not** a comprehensive post-create dump of every default and computed field. `write` compares requested keys, **not** every side effect of a transaction. `unlink` captures a pre-delete snapshot of eligible fields before calling `super()`.

### How values appear

| Field type | Snapshot format | Chatter display | Important limitation |
|---|---|---|---|
| `char`, `text` | Python scalar | Whitespace-normalized text | Truncated to ~240 characters |
| `html` | Plain text from `html2plaintext` | Plain text | HTML formatting discarded |
| `boolean` | Boolean | `Yes` / `No` | Boolean False is `No` |
| `selection` | `{'selection': key, 'label': label}` | Display label | Depends on current selection description |
| `integer`, `float`, `monetary` | Numeric value | Numbers, up to 6 decimal places for floats, trailing zeros removed | Monetary values do **not** include automatically formatted currencies |
| `date`, `datetime` | ORM-returned value | String representation | No custom timezone formatting in this addon |
| `many2one`, `many2many`, `one2many` | Sorted `relation` list: `[id, display_name]` | Related display names, first 12 names plus overflow count | Membership snapshots, not guaranteed child-field detail changes |
| `reference` | `relation` list when read | Technical customization display if allowed | General business visible-type list does not include `reference` |
| `binary` | `{'binary': bool(value)}` | `Attached` / `None` | No file content; replacing nonempty binary with nonempty binary is not detected |

**Formatting limits:** Relation names are capped at 12 entries and 240 characters overall; other textual values at roughly 240 characters; XML/QWeb comparison has different limits described below. The internal `details` JSON stores supported snapshots, not necessarily the exact human note string.

### Create/update/delete behavior and duplicates

- **Create:** one internal event per newly returned record (where captured). Where a business record has chatter, the note can show values provided on creation; the created record remains accessible for `_message_log`.
- **Update:** `before` and `after` values are compared for each record. On a recordset write, each existing record can yield its own internal event/note. Unchanged `vals` yield no custom change event. A prior/native tracked message is not removed.
- **Archive/unarchive:** a changed `active` field turns the event operation into `archive` or `unarchive` rather than `write`, even if other fields were changed in that write. Its direction comes from the new `active` snapshot.
- **Delete:** the internal event is recorded after the underlying unlink with pre-delete field values and `operation='unlink'`; a deleted record cannot receive its own new chatter note. A technical customization delete may still be logged to a model log, subject to resolving its former model.
- **Native tracking:** most standard scalar tracked fields are not re-listed in the custom update note, but nested ORM calls or distinct writes can still create more than one note. This module does not enforce globally unique notifications per business transaction.

## Customization tracking and model resolution

### Exactly which technical objects are watched

`CUSTOMIZATION_MODELS` enumerates these Odoo ORM models; only their captured ORM operations are used:

| Odoo model | Business meaning | How the affected model is determined | Destination when no model found |
|---|---|---|---|
| `ir.ui.menu` | Menus and navigation | Window action (`ir.actions.act_window`) `res_model` if linked; else `''` | `General` |
| `ir.ui.view` | Form/list/kanban views and QWeb templates | Normal view: `view.model`; QWeb: associated `ir.actions.report.model` if found | Normal view: `General` if blank; QWeb: `General` only when Studio context is detected, otherwise `None` |
| `ir.model.fields` | Technical and Studio fields | `model` | `General` if blank |
| `ir.model.fields.selection` | Selection options | `field_id.model` | `General` if blank |
| `ir.actions.act_window` | Window actions | `res_model` | `General` |
| `ir.actions.report` | Report actions | `model` | `General` |
| `ir.actions.server` | Server actions | `model_id.model` | `General` |
| `base.automation` | Automated actions | `model_id.model` | `General` |
| `ir.model.access` | Model access rights | `model_id.model` | `General` |
| `ir.rule` | Record rules | `model_id.model` | `General` |

Every eligible customization also passes through the internal event path. Other Odoo technical models (e.g. `res.users`, `res.groups`, `res.config*`, `res.company`) are tagged technical by prefix and generally **do not** publish a business chatter note; they are **not** automatically members of the per-model customization list.

### What the customization note communicates

- **Identity:** for a view, readable form/list/template name and external XML ID or key where available; for a matched QWeb template, the owning report name and `report_name`; Odoo-generated `gen_key.*` identifiers are intentionally hidden.
- **What changed:** human-readable field values or semantic heading (e.g. Menu Position Changed, Field Added, Report Text Changed, View XML Changed). `VIEW_NOISE_FIELDS` are suppressed to avoid false changes.
- **Actor and origin:** `By <user> (<login>) via Studio · <path>` or web client, Import, server code, as inferred from request context.
- **Code change:** side-by-side old/new source represented as a unified line-based diff in the restricted model Customization Log. If a source-form note is posted, it contains **only the summary** and a pointer to that model's log for code.
- **Notification time:** the normal chatter message timestamp; the separate `global.audit.log.event_date` is a defaulted datetime field.

Technical visible values use `TECH_VALUE_TYPES` (`char`, `boolean`, `selection`, `integer`, `many2one`, `many2many`, `reference`) with exclusions for fields whose names suggest domains, contexts, code, expressions, keys, filters or related sensitive syntax. When creating a customization, blank or default-like values are omitted from the readable summary (`_global_audit_has_value`). This is a **display filter** and does not imply fields were not created in Odoo.

### Menu and field events

`_global_audit_title` makes menus understandable: creation -> **New Menu Created**, deletion -> **Menu Removed**, parent or sequence change -> **Menu Position Changed**, and name change -> **Menu Label Changed**. For fields it distinguishes **New Field Created**, **Field Deleted** and **Field Label Changed**. The generic technical model label is used for other technical objects.

Sequence is an ORM integer for the menu, **not** a guaranteed displayed ordinal position. When multiple menu attributes change together, the title prefers position over name. The detailed line list can still show both supported values.

## Studio form-context routing

### Browser-side lifecycle

`form_context.js` registers `chatter_log_form_context` as a web service and hooks action-manager updates, history `pushState` / `replaceState` and browser `popstate` so it can refresh the current URL. When **not** in Studio it stores the current saved record's path and, where available, the form controller's `resModel` in **per-tab** `sessionStorage` under `chatter_log.form_context`. It clears context on list/home/non-record URLs. In Studio it preserves the pre-Studio form identity across page URL changes/reloads.

For same-origin **POST** requests detected as Studio, its XHR and `fetch` wrappers set:

| Header | Example / value | Meaning |
|---|---|---|
| `X-Chatter-Studio` | `1` | Signals that request originated while Studio was detected; also works for list/kanban Studio without a form record |
| `X-Chatter-Form-Path` | `/odoo/res.partner/7` | Remembered saved source form route, when available |
| `X-Chatter-Form-Model` | `res.partner` | Model hint from the active form controller, when available |

When storage is unavailable or HTTP transport differs, the code is designed to fail without breaking the original RPC. The backend also tries the HTTP `Referer` path as a fallback. Headers are **context hints**, not proof of a user's identity or authorization.

### Server-side resolution and safety checks

`_global_audit_studio_target(actor)` only accepts users in `base.group_system`, tries the explicit form path first and a Referer path second, and invokes `_global_audit_route_record`:

1. Path must start with `/odoo/` or `/scoped_app/` and end with numeric record ID; an optional trailing `/studio` is removed.
2. The previous URL segment must resolve to a model from `action-<numeric-id>`, `action-<module.xmlid>`, action `path`, direct technical model name or `m-<model>`.
3. A provided model hint that conflicts with the resolved route rejects that candidate. If the model is not otherwise resolved, the hint can supply it; consequently, test cross-context and stale-header behavior rather than assuming hints are cryptographically trustworthy.
4. Record must exist, support `_message_log`/`message_ids`, and pass the acting user's `read` **and** `write` access checks.
5. Failed or ambiguous candidates are not routed; model Customization Log creation remains separate.

**Examples supported in source/tests:** `/odoo/contacts/7` when `contacts` is a configured action path; `/odoo/res.partner/7`; `/odoo/m-res.partner/7`; `/odoo/action-base.action_partner_form/7`; `/odoo/action-123/7`; and numeric record routes ending `/studio`. The action path is configuration-dependent; these are route patterns, not promised globally installed URLs.

### Concrete Studio workflow example

1. Administrator opens an existing Contact form and enters Studio.
2. Browser stores that Contact's source form path and sends Studio marker, path and model on a same-origin POST save.
3. Odoo writes an `ir.ui.view` record. The interception takes old/new view XML, metadata, accessible field values and any report-related before/after snapshots.
4. `semantic_changes` classifies the supported XML edit; `_global_audit_affected_model` returns `res.partner` for a normal partner view; `_get_for_model` creates or uses the Contact Customization Log.
5. The Customization Log receives the technical summary, author/source, appropriate code diff and file attachments. If the saved Contact route was safely resolved and authorized, its chatter receives the **summary without source code**.
6. Other Contact records are not automatically updated with the same note. The view change is model-wide, but the source-form note is only contextual.

## View, report and code comparisons

### XML view semantics (`models/view_diff.py`)

The XML parser uses `lxml` with external entity resolution, DTD loading and networking disabled. It inspects a restricted subset of direct field/page/button/group nodes and simple `xpath` targets such as `//field[@name='email']`. It can recognize:

| Change class | Technique / supported cases | Result |
|---|---|---|
| Field Added | A new embedded `<field>` within supported `after`, `before`, `inside` or `replace` instructions | `Field Added: <label>` |
| Field Removed | Empty `position="replace"` targeting a field, or formerly added field no longer in the instructions | `Field Removed: <label>` |
| Field Moved | A named field under a `position="move"` instruction | `Field Moved: <label>` |
| Field/Tab/Button/Group Label Changed | `string` attribute or `position="attributes"` instruction | `Field Label Changed: old → new`, equivalent for other node types |
| Visibility Changed | `invisible` attribute | Old/new `Yes`, `No`, `Default` or `Conditional` |
| Required Changed | `required` attribute | Same normalized states |
| Readonly Changed | `readonly` attribute | Same normalized states |
| Other XML changes | XML differs but no recognized semantic edit | Fallback **View XML Changed**, with source diff where eligible |

Labels of fields are taken from the current model's `_fields` descriptions, not a fully evaluated combined inherited view. The semantic note list is deduplicated and limited to eight entries plus a **More Changes** count. Complex XPath expressions, repeated field instances, nontrivial positions and the previous effective label can defeat exact classification. **Treat the XML diff as the deeper technical reference** when the summary seems incomplete.

### QWeb report differences (`models/report_diff.py`)

For `ir.ui.view` records of `type='qweb'`, `_global_audit_report_snapshot` climbs `inherit_id` to the root and calls `_get_combined_arch()`. `report_changes` tokenizes static text/labels and `t-field` attributes; script/style contents are skipped. It compares old/new token sequences and chooses:

- **Report Label Changed** or **Report Text Changed** for a simple one-to-one static text replacement (the strings are shortened to ~100 characters).
- **Report Field Changed** for one changed `t-field` expression **without publishing the expression in the semantic note**.
- **Report Label/Text/Field Added or Removed** for small insertions/deletions.
- **Report Layout Changed** for complex differences; **Report Updated** if combined template resolution is unavailable.

Up to four semantic report messages are emitted for a comparison. Studio backup views (`web_studio_backup` in view name/key) do not post report notes, and unchanged effective templates are suppressed. The report action is located by searching its `report_name` among inherited keys, stripping `_document` where appropriate and following matching QWeb `t-call` callers for up to three iterations. This supports Studio report copies but is **heuristic**, not a universal report association algorithm. QWeb views may be considered report-like even if no `ir.actions.report` directly maps to them.

### Source diff presentation (`models/code_diff.py`)

1. `_global_audit_code_snapshot` obtains persisted code-like `text`, `char` or `html` values from supported customization models. Recognized names include `arch_db`, `code`, `compute`, `depends`, `related`, `domain`, `domain_force`, `context`, `filter_domain`, `filter_pre_domain`, `print_report_name`, `attachment` and `help`, plus additional fields matching hidden-code name patterns.
2. `_global_audit_code_changes` produces old/new pairs for changed fields; for changed QWeb combined architecture it also adds a **Report Template** pair. Repeated identical old/new code pairs are deduplicated before display/attachment.
3. XML is pretty-printed if parseable. `difflib.unified_diff` is rendered with three context lines, numbered old/new lines, red removed lines (`-`), green added lines (`+`), blue hunk headers and added/removed counts.
4. Visible diff is cut after **150 diff rows** (`MAX_DIFF_LINES=150`); the note indicates how many rows were omitted. **Full previous/new text** is attached when a corresponding side is nonempty; attachment names start `previous_` or `new_`, with sanitized record/field label and `.xml` or `.txt` suffix. Attachments have `text/plain` MIME type.
5. Form chatter never includes this raw source. It may contain a pointer: **Previous and new code: see the Customization Log of this model.**

**Security consequence:** the code diff and attachments can contain real Python code, XML, domains and possibly secrets embedded by customizers. Their confidentiality relies heavily on Customization Log/attachment access. The addon does not perform secret redaction on these source attachments; restrict access and review pasted code before production use.

## Data mapping and synchronization

This addon records **observations**, not a two-way business synchronization engine. Rows below describe exact copy/lookup paths and when they are performed.

| Source | Destination | Trigger | Transformation / direction | Implementing code |
|---|---|---|---|---|
| `env.user.id`, `env.user.name` | `global.audit.log.actor_id`, `.actor_name` | Captured ORM event | Copy current actor, forward only | `models/base.py:_global_audit_emit` |
| `self._name`, `record.id`, readable record name | `global.audit.log.model_name`, `.record_id`, `.record_name` | Captured ORM event | Copy model/identity; name may be fallback | `models/base.py:_global_audit_emit` |
| Captured event | `global.audit.log.operation`, `.category`, `.event_date` | Create/write/unlink | Normalize operation, classify technical prefix; datetime defaulted on create | `models/base.py:_global_audit_emit`; `models/audit_log.py` |
| Allowed old/new field snapshots | `global.audit.log.details` | Captured event | `json.dumps(..., ensure_ascii=False, indent=2, default=str)`, one-way snapshot | `models/base.py:_global_audit_snapshot`, `_global_audit_emit` |
| Model metadata (`ir.model`) | `chatter.log.model.model_id`, `.name`, related `.model` | First supported model customization or admin gear action | Look up `_get(model_name)`; create a log; `model` is stored related technical name | `models/model_log.py:_get_for_model` |
| Technical object (`ir.ui.view`, `ir.ui.menu` etc.) | `chatter.log.model` chatter | Technical ORM event | Resolve affected model; generate summary/source/diffs; post message | `models/base.py:_global_audit_affected_model`, `_global_audit_emit` |
| Same-tab form URL and optional model | HTTP Studio headers | Same-origin Studio POST | Browser context -> request header, one-way and ephemeral | `static/src/js/form_context.js` |
| Request headers/Referer + actor | Source business record chatter | Technical ORM event with successfully validated source | Resolve route and permissions; post only readable summary | `models/base.py:_global_audit_route_record`, `_global_audit_studio_target`, `_global_audit_emit` |
| Business old/new values | Business record `mail.message` | Business ORM event | Render labels/values and send `_message_log`; **not a live related field** | `models/base.py:_global_audit_line`, `_global_audit_emit` |
| Technical old/new source strings | Customization Log `mail.message` + `ir.attachment` | Supported source value changed | Pretty XML, unified diff, create full source attachments; forward only | `models/base.py:_global_audit_code_body`, `_global_audit_attach_code` |
| Legacy module XML ID ownership | New module XML ID ownership | `pre_init_hook` on eligible install | SQL update `ir_model_data.module`, removal of old module row; historical log table retained | `hooks.py` |

**Freshness and stale data:** Stored event snapshots never automatically recompute if a customer, tag, field label, view, user or code changes later. Notes describe the moment of capture, subject to read permissions and the then-current rendering logic. This module does not backfill missed changes or replay historical events.

## Configuration and operational settings

There is **no `res.config.settings` extension**, separate configuration screen, scheduled action, sequence generator or optional scoring algorithm in the provided module. Its behavior is controlled by constants, security groups, asset registration and standard Odoo access rights.

| Configuration point | Where | Default / effect | Operational notes |
|---|---|---|---|
| Dependencies | `__manifest__.py:depends` | `base`, `mail`, `web` | Enterprise `web_studio` is not declared; Studio integration is opportunistic |
| Backend assets | `__manifest__.py:assets` | Two JS files and one XML template in `web.assets_backend` | Browser may need hard refresh after upgrade |
| Audit record exclusion | `models/base.py:EXCLUDED_PREFIXES` | Omit internal/communication/security models | Changing this changes scope and recursion risk; code change required |
| Protected field patterns | `models/base.py:SECRET_PARTS`, `INTERNAL_FIELDS` | Suppress named fields | Not an exhaustive privacy classifier |
| Allowed values | `models/base.py:VISIBLE_TYPES`, `TECH_VALUE_TYPES` | Distinguishes business values and technical display values | Raw source still available to restricted customization log |
| Code-like fields | `models/base.py:CODE_FIELD_NAMES` | Supported old/new code snapshots | Change with care: may expose sensitive code |
| View bookkeeping exclusions | `models/base.py:VIEW_NOISE_FIELDS` | Suppress spurious view notes | Does not eliminate all double writes |
| Technical model resolution | `models/base.py:CUSTOMIZATION_MODELS`, `_global_audit_affected_model` | List of supported customization targets | New types require mapping to an affected model |
| Diff display limit | `models/code_diff.py:MAX_DIFF_LINES` | `150` | Attachments keep full nonempty versions |
| Reader access | `security/security.xml` | `chatter_log.group_audit_reader`, named **Chatter Log Reader** | Assign group intentionally; no reader menu provided |
| Administrator access | `security/ir.model.access.csv`, `views/model_log_views.xml` | Settings users can access model log and see its menu | Access to hidden audit model depends on explicit reader ACL/admin privileges |
| Model log uniqueness | `models/model_log.py:_model_unique` | Unique non-null `model_id` | `General` with null model is an edge case for concurrency |
| Legacy takeover | `hooks.py` / manifest `pre_init_hook` | Runs at install when old addon is detected | Requires DB backup; avoid installing both addon codebases together |

No custom parameter values, email templates, outgoing webhooks, automatic synchronization schedules, external services or cron tasks are configured in these files.

## Technical architecture

### Complete module structure

```text
chatter_log/
├── __init__.py                       # imports models and pre_init_hook
├── __manifest__.py                   # metadata, depends, data, assets and hook
├── hooks.py                          # legacy global_system_audit takeover
├── README.md                         # this guide
├── CHANGELOG.md                      # verified-source release/change notes
├── models/
│   ├── __init__.py                   # imports audit_log, model_log, base
│   ├── base.py                       # global ORM interception, routing, publication
│   ├── audit_log.py                  # global.audit.log restricted history
│   ├── model_log.py                  # chatter.log.model per-model log
│   ├── view_diff.py                  # conservative Studio view XML semantics
│   ├── report_diff.py                # readable effective QWeb comparison
│   └── code_diff.py                  # XML pretty-print and colored source diffs
├── security/
│   ├── security.xml                  # Chatter Log Reader group
│   └── ir.model.access.csv           # three explicit ACL rows
├── views/
│   ├── audit_views.xml               # empty XML root; no audit menu
│   └── model_log_views.xml           # list, form, search, action and technical menu
├── static/src/
│   ├── js/form_context.js           # per-tab Studio context and RPC headers
│   ├── js/customization_log_menu.js  # Settings-admin gear entry
│   └── xml/customization_log_menu.xml# OWL dropdown template
└── tests/
    ├── __init__.py
    ├── test_audit.py                 # TransactionCase regression tests
    └── test_studio_http.py           # HttpCase / headless browser tests
```

### Architectural boundaries

- **Models:** global `base` ORM interception (abstract inheritance), stored `global.audit.log`, stored `chatter.log.model` and their `mail.thread` integration.
- **Client:** OWL component registered in the cog menu and a backend JS service that wraps XHR/fetch; no separate dashboard, custom chart, custom controller or HTTP route is defined.
- **Views:** standard Odoo 19 `<list>` and `<form>` views; no deprecated `<tree>` view in the module's own view XML.
- **Data:** `global.audit.log` is ordinary ORM history; `chatter.log.model` is a normal stored model with `mail.thread`, **not** a SQL view. No SQL analytical view, sequence, QWeb report action owned by this addon or scheduled job is defined.
- **SQL exception:** `hooks.py` intentionally performs SQL changes during a special migration; routine event persistence uses ORM.
- **No additional dependency:** `web_studio` is not in the manifest; the addon detects Studio through browser and HTTP context and watches standard technical Odoo models.

## Data model and method reference

### `global.audit.log` (`models/audit_log.py`)

| Field | Type | Required / default / index | Meaning |
|---|---|---|---|
| `model_name` | `Char` | Required, indexed | Technical model of changed record |
| `record_id` | `Integer` | Indexed | Original record ID, not a `Many2one` foreign key |
| `record_name` | `Char` | Optional | Snapshot/fallback display name |
| `actor_id` | `Many2one('res.users')` | Indexed, `ondelete='set null'` | User reference |
| `actor_name` | `Char` | Required | Actor name copied at event time |
| `event_date` | `Datetime` | Default `fields.Datetime.now`, indexed | Event timestamp |
| `operation` | `Selection` | Required, indexed | `create`, `write`, `unlink`, `archive`, `unarchive` |
| `details` | `Text` | Optional | JSON string containing accepted before/after snapshot data |
| `category` | `Selection` | Indexed | `technical` or `business` (prefix-based classification) |

This model uses `_rec_name='record_name'`, `_order='id desc'`, inherits `mail.thread` and deliberately keeps its **legacy technical model name** to preserve history across rename. There is no new user menu or custom view for this model.

### `chatter.log.model` (`models/model_log.py`)

| Field / control | Type | Behavior |
|---|---|---|
| `name` | `Char`, required, readonly | Human model name from `ir.model.name`, or translated `General` for no-model log |
| `model_id` | `Many2one('ir.model')`, readonly, indexed, cascade | Which business model's customizations this log collects |
| `model` | Stored related `Char` (`model_id.model`) | Technical model name used for display/search |
| `_model_unique` | `models.Constraint('UNIQUE(model_id)', ...)` | Prevents two non-null rows for the same `ir.model`; SQL null caveat noted above |
| `_get_for_model(model_name)` | `@api.model` method | `sudo()` lookup/create under recursion-suppression context; empty string -> `General` |
| `action_open_for_model(model_name)` | `@api.model` method | Checks `base.group_system`, returns a targeted form action or `False` |

### Major Python methods and calls

| Method | Caller / trigger | Purpose and side effects |
|---|---|---|
| `Base._global_audit_enabled` | `create`, `write`, `unlink` | Gate broad ORM capture |
| `Base._global_audit_skip_field` | Snapshot and note generation | Apply field-level exclusions and inverse exception |
| `Base._global_audit_snapshot` | Before/after capture | Read allowed current values and relation display names with actor rights |
| `Base._global_audit_emit` | Each captured change | Create internal event, build formatted note, resolve targets and post under savepoint |
| `Base._global_audit_title` | Note formatting | Human operation labels, specialized for menus/fields |
| `Base._global_audit_line` | Note formatting | Human `old → new` rendering and truncation |
| `Base._global_audit_affected_model` | Technical event | Map customization object to model/General/None |
| `Base._global_audit_customization_log` | Technical event | Retrieve/create log record under savepoint |
| `Base._global_audit_source` / `_source_line` | Technical note | Attribution and HTTP/source context |
| `Base._global_audit_studio_target` | Technical event | Validate actor, request hints and candidate form route |
| `Base._global_audit_route_model` / `_route_record` | Studio route resolver | Resolve action/model/record and check access |
| `Base._global_audit_view_notes` | View change | Call conservative XML semantics helper |
| `Base._global_audit_report_snapshot` / `_report_notes` | QWeb change | Effective combined arch and short comparison |
| `Base._global_audit_report_record` | QWeb view | Find associated report action via inheritance/`t-call` |
| `Base._global_audit_view_identity` / `_view_label` | View note | Readable/technical view identity with generated-key suppression |
| `Base._global_audit_code_snapshot` / `_code_changes` | Technical create/write/unlink | Build code-like old/new pairs |
| `Base._global_audit_unique_code` / `_code_body` | Technical note | Deduplicate source pairs and render visible diff |
| `Base._global_audit_attach_code` | Customization Log post | Create full source attachments under log record and attach to message |
| `Base.create` | ORM create | `super()` then per-record event, report/view snapshots |
| `Base.write` | ORM write | Before/after snapshots, view nested-write guard, no-op suppression, event routing |
| `Base.unlink` | ORM delete | Pre-delete snapshot and post-delete internal event attempt |
| `ChatterLogModel._get_for_model` | Emit and gear RPC | Lazy dedicated log creation |
| `ChatterLogModel.action_open_for_model` | Cog-menu JS | Administrator-gated navigation action |
| `hooks.pre_init_hook` | Installation hook | Migrate legacy module metadata to new technical name |
| `view_diff.semantic_changes` | View note builder | Semantic field/attribute changes from XML instructions |
| `report_diff.report_changes` | Report note builder | Human-readable QWeb token differences |
| `code_diff.diff_rows` / `diff_html` / `pretty` | Code note builder | Unified diff, XML formatting, line numbers and HTML styling |

**No custom `@api.constrains`, `@api.onchange`, controller classes, cron models or report renderers** appear in the supplied addon. The one explicit SQL constraint is `_model_unique`.

## Security and privacy

### ACL matrix from `security/ir.model.access.csv`

| Model | Explicit granted group | Read | Create | Write | Delete | Menu provided? |
|---|---|---:|---:|---:|---:|---|
| `global.audit.log` | `chatter_log.group_audit_reader` | Yes | No | No | No | No |
| `chatter.log.model` | `base.group_system` | Yes | No | Yes | No | Yes, admin-only |
| `chatter.log.model` | `chatter_log.group_audit_reader` | Yes | No | No | No | No reader-specific menu |

There are **no addon-defined `ir.rule` record rules** and no global read access for `base.group_user` in this CSV. ACL privileges are additive with any roles supplied by Odoo or other addons. `base.group_system` has a log-write ACL but cannot create/delete through these explicit CSV rows; the Python `_get_for_model` uses `sudo()` to create log records internally. The custom form UI itself disables editing/deletion. `global.audit.log` records are created by `sudo()` under an internal context; do not infer that every Settings user automatically gains its read access from this file alone.

### Authorization and confidentiality layers

1. **Business chatter:** uses the source record's normal visibility and chatter access. Any user who can read that chatter may see custom snapshots of allowed fields, possibly including related record names. Publication is executed under the actor, after the snapshot has filtered source/related reads. **Reading the message later is not re-filtered per individual field.**
2. **Model Customization Log:** protected by model ACLs; technically rich code diffs are retained here and not placed on business form chatter. Underlying `mail.message` and `ir.attachment` behavior still depends on Odoo rules and other addon permissions.
3. **Studio source-form note:** requires an administrator and explicit read/write checks on a resolved record. HTTP headers are untrusted context hints, so do not treat browser capture as a security boundary.
4. **Internal audit event:** created with elevated rights, and later accessible under the explicit reader ACL (or other effective permissions). `details` may contain readable business values despite field exclusions.
5. **Code attachments:** source strings are captured with `sudo()` on technical records; customizer-supplied code might include secrets. Review reader group membership and Odoo attachment access, and avoid embedding sensitive literal values in report templates or server actions.

**Threat/limitation notes:** name-based secret filtering cannot discover all custom sensitive fields; `base.group_user`-restricted values are allowed because the code assumes only internal note readers; broad interception is not immutable/auditor-grade; deleting messages/logs by authorized high-privilege users is possible. No retention/redaction/erase policy or immutable log signature is defined.

## Installation, migration and upgrade

### Fresh installation

1. Confirm the Odoo server runs an appropriate Odoo 19 build with `base`, `mail` and `web` present. The addon is not shown as a top-level Odoo application (`application=False`).
2. Place the **unchanged directory name** `chatter_log` in an active addons path.
3. Restart Odoo; refresh the Apps list; install **Chatter Log** from Apps (or via the normal Odoo CLI installation workflow).
4. Check the manifest and XML/security data load successfully. If browser assets appear stale, hard-refresh (`Ctrl+Shift+R`).
5. Assign `Chatter Log Reader` only to authorized internal reviewers. A Settings administrator can find **Customization Logs** in the technical menu and the cog menu on supported views.
6. Exercise a normal partner create/change in a development database. Use the QA scenarios below before production deployment.

### Migration from `global_system_audit`

> Database migration path is specific to an **existing installed** legacy addon and is implemented by `hooks.py:pre_init_hook`; this migration is *not* a general-purpose data cleanup or backup operation.

1. **Back up the entire database** and attachments; test on a clone first.
2. Remove `global_system_audit` from the active addons path and place `chatter_log` there. Do **not** leave both plugin folders active as separate modules.
3. Restart Odoo and install `chatter_log` (for example `odoo-bin -d DATABASE -i chatter_log --stop-after-init` with your usual configuration). The existing historical README notes that an initial old-module-not-installable warning may appear during switchover.
4. The hook reads the legacy `ir_module_module` entry and runs only if its state is `installed`, `to upgrade` or `to remove`. It resolves duplicate XML ID names, transfers surviving `ir_model_data.module` owners to `chatter_log`, removes the legacy `base.module_*` XML ID and removes the old module entry.
5. The addon continues to define `global.audit.log` so historical table/model records and associated references can be retained. Existing chatter messages are not replayed or rewritten by this hook.
6. Verify existing internal history, Reader group membership, model Customization Logs, menu visibility, and browser assets. Inspect the specific DB before declaring successful migration; this documentation run did not perform an installation or upgrade.

### Existing `chatter_log` upgrade

Back up the DB, replace addon code with the new build, run the normal `-u chatter_log` upgrade, restart and hard-refresh the backend. The version in `__manifest__.py` remains **19.0.12.0.0** in this documentation-only ZIP. No executable migration, business logic or view/schema file was changed while preparing this guide.

### Post-install master data

No addon-specific customer/product master data is required to install. Business tests need existing business models such as `res.partner`; the optional Product Cost example requires the `product` module. All tests involving Studio need a suitable Studio-like session or request simulation. Enterprise Studio is **not** a manifest dependency.

## Testing and QA checklist

**Evidence separation:** `tests/test_audit.py` and `tests/test_studio_http.py` are the actual **test source files**. The supplied prior `CHANGELOG.md` reports 16/16 passing tests on Odoo 19 Community for version 19.0.12.0.0. Those historical results were **not rerun here**. The manual tests below are **proposed**, not certified as executed.

### Automated tests present in source

| ID | Test method | Verified test intention in supplied source |
|---|---|---|
| AT-01 | `test_partner_archive` | Partner archival creates an internal archive event under the initiating actor |
| AT-02 | `test_many2many_names_and_noop` | Tag display-name change in chatter; repeated equal membership yields no extra note |
| AT-03 | `test_sensitive_field_filter` | Password/token names are filtered, ordinary name allowed |
| AT-04 | `test_studio_route_resolution` | Numeric/XML ID/direct-model/action-path routes; mismatch rejected |
| AT-05 | `test_studio_view_structure_notes` | Field added/removed semantics from Studio XML instructions |
| AT-06 | `test_product_cost_note` | Cost changes on product template; **skips** when `product` not installed |
| HT-01 | `test_studio_view_and_menu_notes` | Studio-like HTTP RPC with form headers posts view/menu summaries on partner chatter; without route no partner note |
| HT-02 | `test_backend_asset_bundle_builds` | Backend JS bundle includes Studio-context service and header |
| HT-03 | `test_browser_form_context_survives_studio_url` | Headless browser per-tab context survives a simulated Studio URL and clears on exit |
| HT-04 | `test_list_studio_change_goes_to_model_log` | List Studio change goes to model log, not arbitrary partner |
| HT-05 | `test_technical_changes_go_to_model_log` | Field/ACL to model log; root menu to General; open action works |
| HT-06 | `test_browser_gear_menu_opens_log` | Headless browser cog menu opens Contact's model log |
| HT-07 | `test_report_change_shows_report_name_and_code` | Named report, readable diff styles and attachments |
| HT-08 | `test_server_action_code_diff` | Server action changed Python code rendered old/new in model log |
| HT-09 | `test_view_saved_without_change_posts_nothing` | Unchanged view saves/noise suppressed; real priority change shown |
| HT-10 | `test_studio_report_copy_named_once` | Studio copy maps to owning report, duplicate diff eliminated, two attachments |

**Suggested runner (adapt to server configuration):** `odoo-bin -d TEST_DATABASE -i chatter_log --test-enable --test-tags /chatter_log --stop-after-init`. Some browser tests need Chrome/headless browser availability. Confirm test decorators `@tagged('post_install', '-at_install')` are honored by your environment, and consider installing `product` to cover the Cost scenario. Do not interpret a skipped test as a pass for that feature.

### Proposed manual cases

| Test ID | Preconditions | Steps | Expected outcome / source |
|---|---|---|---|
| QA-01 | Chatter Log installed; normal Contact | Create contact then change text and tags | Internal event and readable chatter; `Base.create/write`, `_snapshot` |
| QA-02 | Existing Contact with tags | Reassign identical tag set twice | Second same-value write creates no custom update note; `Base.write` |
| QA-03 | Existing Contact | Archive then unarchive | Correct event operations and notes where chatter exists; `Base.write` |
| QA-04 | Supported model without `mail.thread` | Create/update a record | Internal event can exist; no business chatter note; `_has_chatter` |
| QA-05 | Product installed | Change Cost 0→50→75.25 on template | Numeric Cost changes in template chatter, with product-specific environment; `_skip_field` |
| QA-06 | Sensitive test fields and appropriate permissions | Write token, group-restricted and public fields | Protected values are omitted; check both log and chatter; `_skip_field` |
| QA-07 | Admin, saved Contact, Studio | Modify simple `string`, `readonly`, `invisible` view attributes | Model log and, when routing works, source form summary; `semantic_changes` |
| QA-08 | Admin, Studio from list/kanban | Add supported field instruction | Model log receives note; no unrelated record receives it; `_affected_model` |
| QA-09 | Admin, root menu | Rename and reorder menu | `General` log and corresponding title/values; `_global_audit_title` |
| QA-10 | Admin, Settings > Technical | Create a test field, ACL and server action | Corresponding model log records; `_affected_model` |
| QA-11 | Admin, QWeb test template | Change single static label | Report name, summary, red/green diff and attachments in model log; `report_changes` |
| QA-12 | Admin, server action | Change only Python `code` | Full diff in model log, not business form chatter; `_code_changes` |
| QA-13 | Admin, view with no semantic changes | Save identical XML and only `arch_updated` | No additional customization chatter entry; `VIEW_NOISE_FIELDS` |
| QA-14 | Admin, long report XML | Make change producing more than 150 diff rows | Visible diff cut; full nonempty sides attached; `diff_html` |
| QA-15 | Non-admin user | Try source-form routing and gear menu | No admin gear menu; backend form routing denied; `action_open_for_model` returns false |
| QA-16 | Reader-only user | Open valid model log URL; attempt edit/create/delete | Read allowed; no create/write/delete via addon ACL; security CSV |
| QA-17 | Two browser tabs | Open different saved forms, enter Studio independently | Context remains per tab; cannot silently reuse unrelated record; JS storage |
| QA-18 | Multi-company test records | Edit technical settings from one company | No inaccessible record/related data leaks; inspect chatter audience and log ACLs |
| QA-19 | Legacy installed test DB | Back up; switch technical addons; install new module | Old internal history, reader group and IDs retained; verify post-upgrade; `hooks.py` |
| QA-20 | Mass edits/import with thousands of rows | Measure latency, event volume and transaction rollback | Assess capture overhead and transactional behavior; `Base.write`, `_emit` |
| QA-21 | Complex Studio XML/XPath | Move, replace or duplicate fields in inheritance XML | Recognize supported cases; inspect raw diff when semantic summary is incomplete; `view_diff.py` |
| QA-22 | Report code includes test secret (non-production value) | Change source code; inspect all recipients | Source should remain only on restricted customization log; permission audit necessary; `_attach_code` |

## Troubleshooting and limitations

| Symptom | Check first | Likely cause / safe response |
|---|---|---|
| Business change has no extra chatter note | Is model persistent and not excluded? Does record have chatter? Was value actually different? | `_global_audit_enabled`, `_skip_field`, `_has_chatter`; native tracking may deliberately suppress custom line |
| Internal event missing | Is the registry ready; are you in install mode; is it direct SQL or a transient model? | The addon only sees eligible ORM hooks; inspect logs and permissions, then reproduce on a test DB |
| Customization Log absent | Is the edited model in `CUSTOMIZATION_MODELS`? What does `_affected_model` return? | QWeb without known report and non-Studio context can resolve `None`; not all Odoo technical models map to a log |
| Admin cog option missing | View type/action, user system role, browser assets | JS registration only for supported views; update assets/reload; inspect console for asset errors |
| Source form note missing while model log exists | Studio request headers, route, actor group and model hints | Form routing is deliberately conservative; inspect `X-Chatter-*`, Referer and `_route_record` read/write checks |
| Note appears on wrong form / stale form | Check tab URL and sessionStorage lifecycle | Test alternate tabs, navigation and model hint; routing is best effort, not proven for all Enterprise Studio routes |
| View saved but no note | Was XML truly changed after Odoo normalization? | Bookkeeping writes and identical XML intentionally suppressed; compare `arch_db`/code snapshots |
| Generic view/report summary | Is the XML parseable? Are XPath targets simple? | Some semantic changes cannot be classified; inspect restricted code diff/attachment |
| Source diff missing | Is the changed field stored and considered code-like? Was a model log resolved? | `_code_snapshot` restricts field types and names; no diff for equal pretty-printed source |
| No previous/new attachment for one side | Was the old/new side empty? | `_attach_code` creates only nonempty sides; inspect note pair and code snapshot |
| Duplicate chatter notes | Nested writes, independent operations, Odoo native tracking | Some suppression exists, but no global transaction-level deduplication |
| Reader cannot open log | Group membership, model ACL and available navigation | Reader receives ACL only, no dedicated menu; do not widen `base.group_user` access without review |
| Slow imports | Event volume, relation read access, QWeb architecture comparison | Broad ORM interception and per-record reads are potentially costly; benchmark in a clone |
| Old module migration failed | Database backup, old module state, duplicate XML IDs | Review `hooks.py`, inspect module/ir_model_data on cloned DB; never repair by deleting production history blindly |

**Known structural limits:** no direct SQL capture; files/modules outside ORM not tracked; exceptions while taking snapshots may silently omit fields; request-origin inference is heuristic; no explicit audit retention; no tamper-proof guarantee; no automatic replay of old history; no universal Enterprise Studio integration; summary/attachment content can expose values to authorized chatter/log readers; no global transaction deduplication; code is not guaranteed to intercept model implementations that bypass the inherited base methods.

**Historical documentation caution:** Older sections of the *original* README were written for versions when list/kanban Studio did not have per-model log coverage, when only limited form URLs were supported, or when code was not shown. Those historical limitations should **not** be read as the current `19.0.12.0.0` behavior. This README describes the current ZIP source; detailed release context remains in `CHANGELOG.md`.

## New developer quick start

1. **Identify installation and dependencies:** read `__manifest__.py`, `__init__.py` and `hooks.py`. Preserve technical module name `chatter_log` and legacy model `global.audit.log` unless a separate, tested migration is planned.
2. **Trace a business update:** start in `models/base.py:write` → `_global_audit_snapshot` → `_global_audit_skip_field` → `_global_audit_emit` → `_global_audit_line` → `models/audit_log.py`. Check native tracking and `_global_audit_has_chatter` for note visibility.
3. **Trace a customization:** `_global_audit_affected_model` → `_global_audit_customization_log` → `models/model_log.py:_get_for_model` → `_global_audit_emit` → source comparisons and `_message_log`. Test the General fallback and QWeb `None` case.
4. **Trace Studio origin:** read `static/src/js/form_context.js` for storage/headers, then `_global_audit_studio_target`, `_global_audit_route_model` and `_global_audit_route_record` in Python. Read `static/src/js/customization_log_menu.js` for opening model logs.
5. **Change semantics/report logic:** edit only after understanding `models/view_diff.py`, `models/report_diff.py` and `models/code_diff.py`. Avoid putting raw code in source-form chatter and test complicated XML.
6. **Change access:** inspect `security/security.xml`, `security/ir.model.access.csv`, and Odoo's ordinary chatter/attachment security. Never grant broad internal read to source-bearing log records without an explicit review.
7. **Validate:** run all 16 included test methods, then proposed permission/privacy, browser routing, Enterprise Studio and large-import tests. A historical pass noted in the changelog is not a substitute for a fresh test run on the target database.

## Changelog and evidence

For existing features, historical versions, known test claims, migrations and this documentation-only update, see [CHANGELOG.md](CHANGELOG.md). The changelog separates **current functionality verified in code**, **dated historical changes recorded in existing documentation** and the **2026-12-10 documentation revision**. It does not invent releases or imply that Odoo runtime testing occurred during this update.


### Settings-only navigation (19.0.13.0.2)

The existing System Audit menu is now nested under Settings → Technical (`base.menu_custom`). Its XML ID is preserved so upgrading moves the existing menu rather than creating a new app. The module remains `application=False`; audit permissions and tracking are unchanged. Runtime menu visibility has not been tested.

## Integrated natural-language audit search (19.0.14.0.0)

One addon, `chatter_log`, contains the existing Settings → Technical → System Audit views and the AI systray chat. No separate assistant addon is required. The original keyword parser is not included. An administrator's question is translated by a local Ollama model into a structured model, domain, fields, grouping and aggregation plan. The backend validates the plan and uses native `search_count`, `search_read` and `_read_group` under the requesting user's access rights. The result includes an Open matching records button with the same domain and grouping. Native record views retain their own permissions. The chat does not create, write, delete or run arbitrary SQL/Python.

### Setup

Install Ollama on a trusted machine reachable by Odoo, then run `ollama pull qwen2.5:7b` and start the Ollama service. Set Odoo process environment variables as needed:

| Variable | Default / purpose |
|---|---|
| `ODOO_AI_OLLAMA_URL` | `http://127.0.0.1:11434` — trusted Ollama endpoint; use an appropriate private hostname for containers |
| `ODOO_AI_OLLAMA_MODEL` | `qwen2.5:7b` |
| `ODOO_AI_MODELS` | Empty — audit logs only. Optional comma-separated technical model names for current business data; enable only reviewed models. |
| `ODOO_AI_SUMMARIZE` | `1` — local model receives bounded scalar result evidence to produce a narrative; set `0` for ORM results only. Questions, schema and recent chat text are still sent to Ollama. Text/code fields are shown directly rather than sent for summarization. |

No external API key is needed. The service must be installed and running; there is no keyword fallback. Protect the Ollama endpoint, do not expose it publicly, and do not configure an untrusted remote URL. The LLM may misinterpret a question, so inspect the actual matching records and evidence. Search results are limited to 50 rows/groups, but count is the complete matching count. A count of archived events is not the number of currently archived orders. The audit model is always the default; optional business models require explicit administrator configuration rather than unrestricted registry access. The assistant uses the user's primary company plus company-neutral records where a company field is available. Audit access remains system-administrator-only. No previous unrecorded activity is reconstructed; existing calendar-year retention still applies.

### Upgrade / consolidation

Back up the database. If the separate `odoo_ai_assistant` is installed, uninstall it through Apps first (review dependencies and any customizations), then replace/upgrade `chatter_log`. Do not delete the old addon files while it is installed. The unified module preserves the `chatter_log` technical name and does not migrate old assistant policies or chat state. The existing audit database and menu identifiers remain unchanged.

### Proposed QA

- Ask in Banglish about login history and group by user; compare the native search results with the response.
- Ask for archived sale order events; compare `operation=archive` and `model_name=sale.order` with native search.
- Ask who changed a report and request previous/new code; compare the result with the Audit Log form.
- Ask a follow-up question; verify recent chat context is used.
- Try unauthorized model, field, SQL and write requests; verify rejection or read-only results.
- Disable Ollama; verify a configuration error and no fallback fabricated data.
- Check non-system users cannot call the service, and verify native action domain and company scope.

Runtime Odoo and Ollama integration tests have not been executed in the packaging environment.


### Date filter troubleshooting (19.0.14.0.4)
The default current-year filter uses `search_default_filter_event_date`, not `search_default_event_date`. Upgrade the module to refresh the stored action and view. Remove any saved favorite with an invalid datetime domain if the error persists. The date filter uses Odoo native user timezone; the retention cron remains unchanged.
