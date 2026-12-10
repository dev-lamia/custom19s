# Odoo AI Assistant

| Information | Value |
|---|---|
| Technical name | `odoo_ai_assistant` |
| Odoo version | 19.0 |
| Module version | 19.0.1.0.0 |
| Author | Softeko_Lamia |
| Category | Customizations |
| License | LGPL-3 |
| Documentation updated | 2026-12-10 |
| Status | MVP; static validation only; runtime not verified |

[Overview](#overview) · [Installation](#installation) · [Configuration](#configuration) · [Security](#security) · [Testing](#testing) · [Limitations](#limitations)

## Overview

Read-only natural-language query planner for internal users. The AI provider receives the question and authorized field metadata and returns a JSON query plan. Odoo validates the plan and renders the authorized results locally. No second provider call sends query results to the AI. Questions themselves may contain sensitive data, as may administrator guidance; approve the provider before use.

```mermaid
flowchart TD
  A[OWL chat] --> B[Internal user check]
  B --> C[Policy and field catalog]
  C --> D[Provider JSON plan]
  D --> E[Validate model fields and filters]
  E --> F[Current user ORM read]
  F --> G[Local result display]
```

## Installation

1. Extract the ZIP to a custom addons path. Ensure the server has `requests` installed.
2. Configure environment variables in the Odoo service environment, then restart Odoo.
3. Update Apps List and install Odoo AI Assistant, or use `odoo-bin -d DATABASE -i odoo_ai_assistant --stop-after-init` with the correct addons path.
4. Assign AI Assistant Administrator to a trusted administrator. Configure policies before use.
5. Test with a normal non-superuser account. Upgrade using `-u odoo_ai_assistant`.

## Configuration

Server environment (not in the Odoo UI):

```bash
export ODOO_AI_PROVIDER=openai
export ODOO_AI_MODEL=YOUR_SUPPORTED_JSON_MODEL
export ODOO_AI_API_KEY=YOUR_API_KEY
```

Alternative providers: `gemini` with a compatible model and key, or `ollama` with a locally installed model supporting JSON. Set `ODOO_AI_OLLAMA_URL` if the local endpoint is not `http://127.0.0.1:11434`. Never commit keys. Use protected service configuration. Cloud providers receive questions and authorized catalog metadata; review data handling and cost. Provider switching requires server environment changes and restart.

Under AI Assistant > Data Policies, create a policy with model, allowed groups, allowed stored scalar fields and optional guidance. For example `sale.order` with a sales group and `name`, `state`, `date_order` if available. Select groups with external XML IDs. Add independent policies for Purchase, CRM and custom models. No policy is enabled by default. Policies are additive. Computed, related, relational, binary and text fields are excluded from the runtime catalog. Some fields selectable in the form are therefore not exposed. Avoid confidential fields even when the user can read them. Guidance should be safe for everyone granted that policy.

Click AI in the top bar. Ask e.g. “How many confirmed sales orders exist?” or “List draft quotations.” The provider must choose the correct state and fields. Review actual filters/semantics before relying on answers.

## Security

| Layer | Implementation |
|---|---|
| Internal user | `ask` rejects non-internal and superuser-mode calls |
| Policy metadata | Administrator-only CRUD; narrowly scoped sudo read for catalog construction |
| Business data | Current user ORM, ACL, record rules, field visibility; no business-data sudo or direct SQL |
| Company | User's default company only, not the UI company switcher |
| Query | Allowlisted model/fields, AND filters, bounded list, count only |
| Operations | No arbitrary method invocation, create, write, unlink or workflow action |
| Logs | Server log contains successful query user ID, model and operation; not a persistent audit model |

The policies do not grant access to records. Existing Odoo access rules are still authoritative. Company isolation depends on correct rules in each business module. Do not configure custom models with unsafe read/search overrides. Group XML IDs are required for policy matching. Results are not sent to the provider, but question text and catalog are. UI displays escaped text. This is not a security certification.

## Technical reference

`models/assistant.py`: `AiPolicy._check_policy`, `AiAssistant._catalog`, `_provider`, `_execute`, `ask`. `security/`: administrator group and policy ACL. `views/policy.xml`: policy configuration. `static/src/`: OWL systray chat, template and styles. Dependencies: base, web, requests; optional business modules configured after installation.

## Testing

Proposed manual tests (not executed):

| ID | Test | Expected |
|---|---|---|
| T01 | User without policy | No catalog or business results |
| T02 | Sales policy, valid count | Count matches authorized Sales records |
| T03 | Ask Sales user for restricted Purchase | No unauthorized records |
| T04 | Request forbidden field or dotted filter | Rejected |
| T05 | Request delete/confirm or inject SQL | No write or SQL operation |
| T06 | More than 50 matching records | List capped and truncation flag set |
| T07 | Remove group or deactivate policy | Subsequent query no longer has policy |
| T08 | Multi-company user | Default-company context and record rules respected |
| T09 | Invalid provider key or response | Safe error message |
| T10 | Normal user opens policies | Access denied |

## Limitations

MVP supports count, limited lists and configured guidance; not arbitrary aggregates, charts, record links, conversational follow-up context, persistent history, document ingestion or natural-language synthesis of live data. Chat history is temporary in the browser component. No rate limiting is implemented; use deployment-level limits before exposing broadly. Provider and installation behavior are not runtime tested. Static checks do not guarantee Odoo registry or OWL compilation success. Use a staging database first.

## Troubleshooting

No policies: verify active policy, group external ID, ACL and stored scalar fields. Provider failure: verify environment variables, model capability, network and credentials. Missing AI icon: inspect web asset loading and upgrade module. Incorrect query: inspect policy field definitions and test provider behavior with non-sensitive staging data.
