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

Schema:

- `schemas/paper_real_pilot_preauth_packet.schema.json`
- `schemas/paper_real_pilot_runtime_authorization_request.schema.json`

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

## Pilot Scenario Matrix

Recommended future sequence:

| Stage | Scenario | Boundary |
| --- | --- | --- |
| P1 | Zotero metadata-only pilot | No attachments or full text. |
| P2 | Obsidian allowlisted note pilot | No vault-wide scan; note is not `VERIFIED_SOURCE`. |
| P3 | RAG retrieval evidence pilot | EvidenceManifest required; no raw private source output. |
| P4 | Redacted paper excerpt pilot | Redaction record required; no raw paragraph persistence. |
| P5 | Live WriteLab pilot | Dedicated authorization and token redaction required. |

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
