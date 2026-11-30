# Global System Audit & Chatter Tracking

| Information | Value |
|---|---|
| Technical name | global_system_audit |
| Odoo version | 19.0 (target) |
| Module version | 19.0.1.0.0 |
| Author | Softeko_Lamia |
| Documentation updated | 2026-11-30 |
| Status | Initial implementation; runtime not verified |

## Installation
Copy the module directory into a custom addons path, restart Odoo, update Apps List and install. Use a staging database first. Assign the System Audit Reader group to trusted audit administrators only, then open System Audit > All Changes. Audit readers can see records across companies; do not grant this group to ordinary users.

## Features
Global base ORM inheritance observes eligible create, write and unlink calls. Explicitly supplied stored fields are captured as JSON old/new values, including relation IDs. Archive/unarchive is identified from active changes. Menu names, sequence and parent IDs are captured when written through the ORM. Studio field definitions and view updates are captured through their technical models; XML/code and configuration values are withheld for safety. The audit record has its own chatter with captured details and actor. Source records supporting mail.thread receive a generic audit note when permitted; native tracking remains enabled. Deleted records retain central history. Search filters cover technical/business changes, menus, fields, views, archive and deletion.

## Architecture
`models/base.py` extends base CRUD and snapshots fields without sudo. `models/audit_log.py` stores audit events; audit creation uses sudo internally. `security/` restricts audit record reading to a dedicated group and denies normal CRUD modification. `views/audit_views.xml` provides list, form and search views. Chatter posting is best effort using savepoints; central log insertion failure rolls back the business transaction. Audit records, internal mail, bus, attachment, authentication and logging models, transient models, non-auto models and installation/registry initialization are excluded. No external dependencies beyond base/mail.

## Limitations and security
Not a tamper-proof compliance system. Database administrators, privileged code, context bypass, direct SQL, filesystem changes and operations bypassing base CRUD are outside guaranteed coverage. Stored computed changes not present in write values, cascades, translations, defaults and Studio-specific behavior are not exhaustively captured. Relation IDs are not display names. View architecture and sensitive named fields are withheld; arbitrary personal or confidential data may still be captured in other fields. Restrict audit access and review privacy obligations. Actor is the ORM execution user, not necessarily the original human behind an automated action. Source chatter may show both native tracking and an audit summary. No automatic retention, configuration screen, or chatter injection into technical forms is implemented. High volume operations can incur significant overhead. Audit is not retroactive. Test backups, upgrades, uninstall and bulk imports before production.

## Proposed QA
- Rename a menu; inspect old/new name and actor.
- Move a menu; inspect parent_id and sequence.
- Create a Studio field, change its label and edit a view; inspect technical events.
- Archive/unarchive a contact; inspect audit and source chatter.
- Delete a record; confirm central history remains.
- Test relation updates, bulk imports, rollback, multi-company access and restricted user access.
- Verify secrets and XML bodies are withheld and audit recursion does not occur.
- Verify installation and upgrade on a clean Odoo 19 database with Enterprise Studio.

No runtime tests have been executed.
