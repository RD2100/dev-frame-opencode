# Paper Real Pilot Authorization Gate

Status: local contract gate only.

This gate prepares the paper workflow for a future real pilot without touching
real private sources. It does not access Zotero, Obsidian, PDFs, live WriteLab,
OpenCode, daemon workers, ChatGPT/CDP, browser sessions, cloud services, or
private paper content.

## Purpose

`REAL_PILOT_AUTHORIZATION_GATE_A1` defines the minimum contracts required before
any real paper pilot may be considered:

- `schemas/paper_runtime_authorization.schema.json`
- `schemas/paper_evidence_manifest.schema.json`
- `ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate`

The default state is fail-closed. Missing, expired, revoked, mismatched, or
incomplete authorization returns `HUMAN_REQUIRED` or `BLOCKED`.

## RuntimeAuthorization

Real pilot authorization must include:

- `authorization_id`
- `task_id`
- `authorized_by`
- `created_at`
- `expires_at`
- `allowed_sources`
- `allowed_repo_paths`
- `allowed_operations`
- `sensitive_fields`
- `redaction_policy_ref`
- `human_gate_ref`
- `evidence_manifest_ref`
- `preflight_status = "pass"`
- `revocation_status = "active"`

Live or private-source booleans default to blocked in fixture guidance. They must
be explicit for any future real pilot:

- `external_runtime_allowed`
- `live_writelab_allowed`
- `real_zotero_allowed`
- `real_obsidian_allowed`
- `real_pdf_allowed`
- `real_paper_excerpt_allowed`

## Redaction Policy

Sensitive paper fields are blocked by default:

- `paragraph_text`
- `full_text`
- `private_note_raw`
- `pdf_text`
- `matched_text`
- `text_span`
- `writelab_token`
- `Authorization header`
- `zotero_attachment_path`
- `obsidian_absolute_path`
- `user_identifier`

Redacted excerpts still require RuntimeAuthorization. Private full text remains
`human_required`.

## EvidenceManifest

Real pilot evidence must record:

- `source_records`
- `retrieval_records`
- `redaction_records`
- `runtime_authorization_ref`
- `commands_run`
- `tests_run`
- `artifacts_generated`
- `raw_sensitive_fields_absent = true`
- `contains_real_private_content = false`
- `contains_live_writelab_payload = false`
- `reviewer_required = true`

Obsidian notes may be `USER_NOTE_LEAD`; they must not be promoted to
`VERIFIED_SOURCE`.

## Blocking Rules

These cases must not proceed:

- real Zotero without RuntimeAuthorization
- real Obsidian without RuntimeAuthorization
- real PDF or full text without RuntimeAuthorization
- live WriteLab without dedicated authorization flags
- private RAG retrieval without EvidenceManifest
- citation claim without `VERIFIED_SOURCE`
- Obsidian note treated as `VERIFIED_SOURCE`
- synthetic/offline candidate promoted to final acceptance

## Verification

Focused local tests:

```powershell
$env:PYTHONPATH='src'
python -m pytest tests\test_paper_runtime_authorization_gate.py -q
python -m pytest tests\test_paper_evidence_manifest.py -q
python -m pytest tests\test_paper_real_pilot_blocking.py -q
python -m pytest tests\test_paper_real_pilot_local_dry_run.py -q
```

Local dry-run CLI:

```powershell
$env:PYTHONPATH='src'
python -m ai_workflow_hub.cli paper real-pilot-dry-run `
  --output paper-real-pilot-local-dry-run.json
```

Supported fixture scenarios:

- `metadata-only-pass`
- `missing-authorization`
- `live-writelab-blocked`
- `private-rag-blocked-without-manifest`
- `unverified-citation`
- `final-acceptance-blocked`

The local dry-run report now records the matching agent-acceptance rule
evidence:

- task: `AGENT_ACCEPTANCE_PAPER_REAL_PILOT_RULES_A1`
- commit: `fcb5ea837f99614e233622e3cd8e91c8f05327ff`
- verdict: `accepted_with_limitations`

This only satisfies the local governance-rule dependency for fixture dry-runs.
It does not grant RuntimeAuthorization and does not allow real Zotero,
Obsidian, PDF, private RAG, or live WriteLab access.

Preauthorization packet CLI:

```powershell
$env:PYTHONPATH='src'
python -m ai_workflow_hub.cli paper real-pilot-preauth `
  --output paper-real-pilot-preauth-packet.json
```

Existing offline paper boundaries should also remain green:

```powershell
$env:PYTHONPATH='src'
python -m pytest tests\test_citation_integrity.py tests\test_zotero_metadata_adapter.py tests\test_obsidian_note_adapter.py tests\test_paper_rag_evidence.py tests\test_paper_mvp_contracts.py -q
python -m pytest tests\test_paper_business_capability_validation.py -q
python -m pytest tests\test_writelab_adapter.py tests\test_writelab_client.py -q
python -m pytest tests\test_paper_acceptance_gate.py tests\test_paper_task_spec_contract.py -q
git diff --check
```

## Non-Claims

This gate does not mean:

- real Zotero is connected
- real Obsidian is scanned
- real PDFs or full text are read
- live WriteLab is callable
- real paper pilot has started
- final governance acceptance has been reached
- a preauthorization packet has been approved by a human
- agent-acceptance rule readiness authorizes real resource access

## Agent-Acceptance Rule Request

Before any real pilot, agent-acceptance should enforce matching rules for:

- RuntimeAuthorization required for private source access.
- EvidenceManifest required for real pilot.
- Redaction policy required.
- Expired, revoked, or missing human gate fails closed.
- Synthetic/offline/local dry-run evidence cannot be final acceptance.
- Obsidian notes cannot be `VERIFIED_SOURCE`.
- Citation claims require `VERIFIED_SOURCE`.
- Raw sensitive fields must be absent or redacted.
