# Paper Real Pilot Preauthorization Packet

Status: local-only preauthorization packet.

This document describes the machine-checkable packet generated before any real
paper pilot can be requested. It does not authorize real resource access.

## CLI

```powershell
$env:PYTHONPATH='src'
python -m ai_workflow_hub.cli paper real-pilot-preauth `
  --output paper-real-pilot-preauth-packet.json
```

RuntimeAuthorization request CLI:

```powershell
$env:PYTHONPATH='src'
python -m ai_workflow_hub.cli paper real-pilot-authorization-request `
  --output paper-real-pilot-runtime-authorization-request.json
```

Human RuntimeAuthorization decision CLI:

```powershell
$env:PYTHONPATH='src'
python -m ai_workflow_hub.cli paper real-pilot-authorize-metadata `
  --authorized-by user_chat_authorization `
  --output paper-real-pilot-human-runtime-authorization-decision.json
```

Schema:

- `schemas/paper_real_pilot_preauth_packet.schema.json`
- `schemas/paper_real_pilot_runtime_authorization_request.schema.json`
- `schemas/paper_real_pilot_human_runtime_authorization_decision.schema.json`

## Packet Purpose

The packet prepares future human review by collecting:

- Human RuntimeAuthorization request template.
- Pilot scenario matrix.
- Agent-acceptance rule handoff.
- Reviewer verdict template.
- Fixture authorization anti-reuse requirement.

It explicitly records:

- `human_runtime_authorization_required = true`
- `agent_acceptance_rules_required = true`
- `fixture_authorization_reusable_for_real_access = false`
- `live_resource_access_permitted = false`
- `external_runtime_allowed = false`

The `human_runtime_authorization_request_template` is a closed template shape,
not a live grant. It must keep `live_resource_access_permitted = false` until a
future scoped human RuntimeAuthorization is issued, and it cannot carry raw
payload fields such as `paragraph_text`, `pdf_text`, attachment paths, or
WriteLab payloads.

The RuntimeAuthorization request narrows the first real pilot request to:

- `requested_pilot_stage = "zotero_metadata_only"`
- `requested_sources = ["zotero_metadata"]`
- `requested_operations = ["real_zotero_metadata"]`

The request is not an authorization. It keeps:

- `request_status = "RUNTIME_AUTHORIZATION_REQUIRED"`
- `request_is_authorization = false`
- `live_resource_access_permitted = false`
- `real_zotero_allowed = false`
- `real_obsidian_allowed = false`
- `real_pdf_allowed = false`
- `real_paper_excerpt_allowed = false`
- `live_writelab_allowed = false`

When the human decision CLI is used, it grants only:

- `decision_status = "APPROVED_METADATA_ONLY_ZOTERO_PILOT"`
- `runtime_authorization.task_id = "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1"`
- `runtime_authorization.allowed_sources = ["zotero_metadata"]`
- `runtime_authorization.allowed_operations = ["real_zotero_metadata"]`
- `runtime_authorization.real_zotero_allowed = true`
- `runtime_authorization.live_resource_access_permitted = true`

It still keeps all non-Zotero resources blocked and does not start the pilot:

- `real_pilot_execution_started = false`
- `final_acceptance_claimed = false`
- `runtime_authorization.real_obsidian_allowed = false`
- `runtime_authorization.real_pdf_allowed = false`
- `runtime_authorization.real_paper_excerpt_allowed = false`
- `runtime_authorization.live_writelab_allowed = false`
- `runtime_authorization.external_runtime_allowed = false`
- `runtime_authorization` is a closed metadata-only shape; raw payload fields
  such as `paragraph_text`, `pdf_text`, attachment paths, or WriteLab payloads
  are invalid in the human authorization decision packet.
- `agent_acceptance_rules` is a closed governance-readiness summary. It must
  keep `real_resource_authorization_granted = false` and cannot carry a
  `runtime_authorization_ref` or other live-resource grant.

## Pilot Scenario Matrix

Recommended future sequence:

| Stage | Scenario | Boundary |
| --- | --- | --- |
| P1 | Zotero metadata-only pilot | No attachments or full text. |
| P2 | Obsidian allowlisted note pilot | No vault-wide scan; note is not `VERIFIED_SOURCE`. |
| P3 | RAG retrieval evidence pilot | EvidenceManifest required; no raw private source output. |
| P4 | Redacted paper excerpt pilot | Redaction record required; no raw paragraph persistence. |
| P5 | Live WriteLab pilot | Dedicated authorization and token redaction required. |

Each `pilot_scenario_matrix` item is a closed boundary description. Scenario
items must keep redaction, EvidenceManifest, reviewer verdict, and
agent-acceptance rule requirements enabled, and cannot carry live-resource
grant fields.

## Reviewer Verdict Format

Allowed future verdicts:

- `APPROVED_FOR_METADATA_ONLY_PILOT`
- `APPROVED_FOR_ALLOWLISTED_NOTE_PILOT`
- `APPROVED_FOR_REDACTED_EXCERPT_PILOT`
- `APPROVED_FOR_LIVE_WRITELAB_PILOT`
- `HUMAN_REQUIRED`
- `BLOCKED`
- `REJECTED`

The template starts as `HUMAN_REQUIRED`; it is not self-approving.
The `reviewer_verdict_template` is also a closed template shape. It cannot set
approval verdicts, approved sources, approved operations, or live-resource grant
fields until a future reviewer issues a separate scoped verdict.

## Agent-Acceptance Handoff

Before real pilot, agent-acceptance should implement matching rules for:

- RuntimeAuthorization required for private source access.
- EvidenceManifest required for real pilot.
- Redaction policy required.
- Fixture authorization cannot authorize real access.
- Expired, revoked, or missing human gate fails closed.
- Synthetic/offline/local dry-run cannot be final acceptance.
- Obsidian notes cannot be `VERIFIED_SOURCE`.
- Citation claims require `VERIFIED_SOURCE`.
- Raw sensitive fields must be absent or redacted.

## Non-Claims

The packet does not mean:

- real pilot is ready
- real Zotero is ready
- real Obsidian is ready
- real PDF/full text is ready
- live WriteLab is ready
- final governance acceptance is reached
- a RuntimeAuthorization request has been approved
- a RuntimeAuthorization decision has executed the real pilot
