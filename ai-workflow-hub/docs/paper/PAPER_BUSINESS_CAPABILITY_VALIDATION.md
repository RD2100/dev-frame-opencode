# Paper Business Capability Validation

Status: synthetic/offline validation candidate.

This document indexes local evidence for the paper workflow business capability.
It does not claim live WriteLab, real paper text, ChatGPT/CDP, OpenCode, daemon
worker, or cloud execution readiness. Those paths still require fresh
RuntimeAuthorization and separate live-flow approval.

Machine-readable artifact:

- CLI: `aihub paper business-validate --output <path>.json`
- Schema: `schemas/paper_business_validation_report.schema.json`
- Profile: `paper_business_validation_report`
- Status: `BUSINESS_CAPABILITY_VALIDATION_CANDIDATE`
- Governance gate: `sd07_governance_gate.gate_id = "SD-07"`
- Next gate before real pilot: `PAPER_REAL_PILOT_AUTHORIZATION_GATE.md`

The JSON report is candidate evidence only. It is intentionally constrained to
`validation_mode = synthetic_offline` and
`runtime_authorization_required_for_real_content = true`.

Offline MVP candidate fields included in the report:

- `paper_capability_map_status = "candidate_ready"`
- `citation_integrity_gate_status = "candidate_ready"`
- `zotero_metadata_adapter_status = "fixture_only_candidate"`
- `obsidian_note_adapter_status = "fixture_only_candidate"`
- `rag_evidence_contract_status = "candidate_ready"`
- `writelab_diagnostic_boundary_status = "fixture_or_mock_only"`
- `privacy_boundary_status = "private_sources_blocked_without_authorization"`
- `human_authorization_required_for_private_sources = true`

Real pilot progress fields included in the report:

- `real_pilot_progress.offline_mvp_candidate_ready = true`
- `real_pilot_progress.real_pilot_authorization_gate_ready = true`
- `real_pilot_progress.local_real_pilot_dry_run_ready = true`
- `real_pilot_progress.real_pilot_preauth_packet_ready = true`
- `real_pilot_progress.agent_acceptance_paper_real_pilot_rules_ready = true`
- `real_pilot_progress.local_only_dry_run_after_agent_acceptance_ready = true`
- `real_pilot_progress.runtime_authorization_request_ready = true`
- `real_pilot_progress.human_runtime_authorization_decision_ready = true`
- `real_pilot_progress.real_zotero_metadata_only_pilot_entrypoint_ready = true`
- `real_pilot_progress.real_private_source_access_blocked = true`
- `real_pilot_progress.live_writelab_blocked = true`
- `real_pilot_progress.final_acceptance_not_claimed = true`
- `real_pilot_progress.agent_acceptance_rule_required_before_real_pilot = true`

## Scope

Validated with synthetic/offline/mock inputs:

- User-facing paper CLI command surface is present.
- Synthetic lifecycle covers `go`, `resume`, `ledger`, `evidence`, `validate`,
  `status`, and `list`.
- Unit-level command coverage exists for `create` and `run`.
- Closeout `report` includes a redacted reviewer pack boundary.
- `audit` packages local evidence and fails closed on sensitive payloads.
- `verify`, `checkpoint`, and `verify-chain` have local verifier tests.
- WriteLab adapter/client coverage uses fixtures or mock transports, not live
  external services.
- Citation integrity, Zotero metadata-only, Obsidian fixture notes, and RAG
  retrieval evidence are covered by offline helper tests and synthetic fixtures.

Out of scope for this phase:

- Real manuscript/full-text processing.
- Real Zotero private-library access.
- Real Obsidian vault scanning.
- Live WriteLab calls.
- Live OpenCode, ChatGPT/CDP, daemon worker, or cloud runs.
- Final acceptance of a real paper result.
- Real pilot execution. RuntimeAuthorization, preauthorization packet, and
  agent-acceptance paper real pilot rules now support local-only dry-run
  evidence, but real resources still require a fresh human authorization gate.

## Evidence Matrix

| Capability | Local evidence |
| --- | --- |
| `paper create` | `tests/test_paper_cli.py::TestPaperCreate` |
| `paper run` | `tests/test_paper_cli.py::TestPaperRun` |
| `paper go` | `tests/test_paper_a19_safe_e2e.py::TestA19LifecycleChain::test_go_creates_run_human_required` |
| `paper resume` | `tests/test_paper_a19_safe_e2e.py::TestA19LifecycleChain::test_resume_approved` |
| `paper status` | `tests/test_paper_a19_safe_e2e.py` lifecycle status checks |
| `paper list` | `tests/test_paper_a19_safe_e2e.py` lifecycle list checks |
| `paper ledger` | `tests/test_paper_a19_safe_e2e.py::test_ledger_after_resume` |
| `paper evidence` | `tests/test_paper_a19_safe_e2e.py` evidence manifest checks |
| `paper validate` | `tests/test_paper_a19_safe_e2e.py` validation checks |
| `paper report` | `tests/test_paper_a23_closeout_report.py` and `tests/test_paper_a23b_closeout_hardening.py` |
| `paper audit` | `tests/test_paper_a25_audit_package.py` and `tests/test_paper_a26_audit_hardening.py` |
| `paper verify` | `tests/test_paper_a28_verify_command.py` |
| `paper checkpoint` | `tests/test_paper_a34_external_checkpoint.py` and `tests/test_paper_a35_checkpoint_strict_verify.py` |
| `paper verify-chain` | `tests/test_paper_a32_anchor_chain_verify.py` and related strict policy tests |
| Paper graph offline mode | `tests/test_paper_graph.py` |
| WriteLab adapter offline fixtures | `tests/test_writelab_adapter.py` |
| WriteLab client mock transport and authorization | `tests/test_writelab_client.py` |
| Local real pilot dry-run gate | `tests/test_paper_real_pilot_local_dry_run.py` |
| Real pilot preauthorization packet | `tests/test_paper_real_pilot_preauth_packet.py` |
| RuntimeAuthorization request packet | `tests/test_paper_real_pilot_authorization_request.py` |
| Human RuntimeAuthorization decision packet | `tests/test_paper_real_pilot_authorization_request.py` |
| Real Zotero metadata-only pilot entrypoint | `tests/test_paper_real_zotero_metadata_only_pilot.py` |
| Agent-acceptance paper real pilot rules dependency | `real_pilot_progress.agent_acceptance_paper_real_pilot_rules_ready = true` |

## Business Acceptance Boundaries

Local validation can support a parent-repo status of
`BUSINESS_CAPABILITY_VALIDATION_CANDIDATE` when all listed checks pass.

It must not be reported as final live readiness unless all of the following are
separately satisfied:

- Fresh RuntimeAuthorization exists for real paper sensitive input.
- Live WriteLab dispatch is explicitly approved.
- Reviewer-side evidence confirms no raw `paragraph_text`, `writelab_token`,
  `matched_text`, `text_span`, or WriteLab payload entered state/report/audit
  ZIP outputs.
- Final acceptance comes from structured `acceptance.status == "accepted"` and
  not from workflow status, test summary, ZIP validation, or reviewer pack text.
- SD-07 live readiness requires a dedicated pilot TaskSpec before live WriteLab
  or real paper-content dispatch.
- Agent-acceptance rule readiness is governance evidence only; it does not
  authorize real Zotero, Obsidian, PDF, private RAG, or live WriteLab access.
- A RuntimeAuthorization request packet is not a RuntimeAuthorization grant; it
  remains `RUNTIME_AUTHORIZATION_REQUIRED` until a human gate approves it.
- A RuntimeAuthorization decision packet may approve Zotero metadata-only access
  without executing the real pilot or authorizing attachments, PDFs, full text,
  Obsidian, private RAG, redacted excerpts, or live WriteLab.
- The Zotero metadata-only pilot returns `ZOTERO_METADATA_CONNECTION_REQUIRED`
  until a human-approved decision path and user-provided export file are present.

`human_required`, `blocked`, `failed`, `completed`, and
`accepted_with_limitation` are not final acceptance.

Reviewer packs are non-authoritative evidence containers:

- `summary_is_non_authoritative = true`
- `reviewer_pack_is_final_verdict = false`
- `workflow_report_is_final_verdict = false`
- `cannot_claim_final_success = true`

The machine-readable validation report repeats these boundaries:

- `candidate_evidence_is_final_acceptance = false`
- `workflow_status_is_final_acceptance = false`
- `reviewer_pack_is_final_verdict = false`
- `workflow_report_is_final_verdict = false`
- `audit_zip_validation_is_final_acceptance = false`
- `test_summary_is_final_acceptance = false`
- `final_acceptance_requires = "acceptance.status == accepted"`

SD-07 is exposed in the JSON report as:

- `sd07_governance_gate.gate_id = "SD-07"`
- `sd07_governance_gate.gate_status = "visible_candidate_gate"`
- `sd07_governance_gate.candidate_evidence_only = true`
- `sd07_governance_gate.real_paper_content_status = "blocked_until_fresh_runtime_authorization"`
- `sd07_governance_gate.live_writelab_status = "blocked_until_dedicated_pilot_taskspec"`

## Suggested Verification Commands

Run from repository root with the current checkout on `PYTHONPATH`:

```powershell
$env:PYTHONPATH='D:\devframe-system\dev-frame-opencode\ai-workflow-hub\src'
python -m ai_workflow_hub.cli paper business-validate `
  --output .\paper-business-validation.json
python -m pytest `
  ai-workflow-hub/tests/test_paper_business_capability_validation.py `
  ai-workflow-hub/tests/test_paper_a19_safe_e2e.py `
  ai-workflow-hub/tests/test_paper_a20_real_e2e.py `
  ai-workflow-hub/tests/test_paper_cli.py `
  ai-workflow-hub/tests/test_paper_cli_a18.py `
  ai-workflow-hub/tests/test_paper_cli_a18b.py `
  ai-workflow-hub/tests/test_paper_a23_closeout_report.py `
  ai-workflow-hub/tests/test_paper_a23b_closeout_hardening.py `
  ai-workflow-hub/tests/test_paper_a25_audit_package.py `
  ai-workflow-hub/tests/test_paper_a26_audit_hardening.py `
  ai-workflow-hub/tests/test_paper_a28_verify_command.py `
  ai-workflow-hub/tests/test_paper_a32_anchor_chain_verify.py `
  ai-workflow-hub/tests/test_paper_a34_external_checkpoint.py `
  ai-workflow-hub/tests/test_paper_a35_checkpoint_strict_verify.py `
  ai-workflow-hub/tests/test_paper_graph.py `
  ai-workflow-hub/tests/test_writelab_adapter.py `
  ai-workflow-hub/tests/test_writelab_client.py `
  -q
```

## Remaining Gaps

- No real paper/full-text validation in this phase.
- No live WriteLab connectivity validation in this phase.
- No daemon worker or OpenCode live execution in this phase.
- Business capability evidence is still distributed across focused tests; the
  JSON report, schema, this document, and
  `test_paper_business_capability_validation.py` act as the local reviewer
  index.
