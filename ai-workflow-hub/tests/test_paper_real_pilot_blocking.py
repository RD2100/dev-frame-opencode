from __future__ import annotations

from datetime import datetime, timezone

from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    BLOCKED,
    NEEDS_SOURCE_VERIFICATION,
    PASS,
    SENSITIVE_FIELDS,
    evaluate_real_pilot_request,
)


def auth(**overrides):
    data = {
        "authorization_id": "auth-real-pilot-a1",
        "task_id": "REAL_PILOT_AUTHORIZATION_GATE_A1",
        "project_id": "dev-frame-opencode",
        "workflow_type": "paper",
        "authorized_by": "module-gpt-reviewer",
        "created_at": "2026-06-15T00:00:00+00:00",
        "expires_at": "2026-06-16T00:00:00+00:00",
        "allowed_sources": ["zotero_metadata", "rag_private_source"],
        "allowed_repo_paths": ["ai-workflow-hub/docs/paper"],
        "allowed_operations": ["real_zotero_metadata", "private_rag_retrieval"],
        "sensitive_fields": sorted(SENSITIVE_FIELDS),
        "redaction_policy_ref": "redaction-policy-a1",
        "human_gate_ref": "human-gate-a1",
        "evidence_manifest_ref": "manifest-a1",
        "authorization_kind": "human_runtime_authorization",
        "resource_binding": "live_resource",
        "fixture_authorization_reusable_for_real_access": False,
        "live_resource_access_permitted": True,
        "external_runtime_allowed": False,
        "live_writelab_allowed": False,
        "real_zotero_allowed": True,
        "real_obsidian_allowed": False,
        "real_pdf_allowed": False,
        "real_paper_excerpt_allowed": False,
        "preflight_status": "pass",
        "revocation_status": "active",
    }
    data.update(overrides)
    return data


def policy():
    return {
        "policy_id": "redaction-policy-a1",
        "sensitive_fields_blocked_by_default": True,
        "sensitive_fields": sorted(SENSITIVE_FIELDS),
        "redacted_excerpt_requires_runtime_authorization": True,
        "private_full_text_status": "human_required",
    }


def manifest(**overrides):
    data = {
        "manifest_id": "manifest-a1",
        "task_id": "REAL_PILOT_AUTHORIZATION_GATE_A1",
        "runtime_authorization_ref": "auth-real-pilot-a1",
        "source_records": [
            {
                "source_id": "zotero:item:ABC123",
                "source_type": "zotero_metadata",
                "source_level": "VERIFIED_SOURCE",
                "privacy_level": "metadata_only",
                "path_or_citation_key": "doe2026metadata",
                "retrieved_at": "2026-06-15T00:00:00+00:00",
                "stale_status": "fresh",
                "hash_or_metadata_fingerprint": "sha256:metadata",
            }
        ],
        "retrieval_records": [{"retrieval_id": "ret-a1"}],
        "redaction_records": [{"field": "paragraph_text", "action": "blocked", "status": "pass"}],
        "commands_run": ["pytest"],
        "tests_run": ["tests/test_paper_real_pilot_blocking.py"],
        "artifacts_generated": ["manifest-a1.json"],
        "raw_sensitive_fields_absent": True,
        "contains_real_private_content": False,
        "contains_live_writelab_payload": False,
        "reviewer_required": True,
    }
    data.update(overrides)
    return data


def request(**overrides):
    data = {
        "task_id": "REAL_PILOT_AUTHORIZATION_GATE_A1",
        "project_id": "dev-frame-opencode",
        "operation": "real_zotero_metadata",
        "source": "zotero_metadata",
        "repo_path": "ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_AUTHORIZATION_GATE.md",
        "runtime_authorization": auth(),
        "redaction_policy": policy(),
        "evidence_manifest": manifest(),
    }
    data.update(overrides)
    return data


def test_real_zotero_request_without_authorization_is_blocked():
    result = evaluate_real_pilot_request(
        request(real_zotero_requested=True, runtime_authorization=None)
    )

    assert result["status"] == BLOCKED
    assert "real_zotero_requested_without_authorization" in result["reasons"]


def test_private_rag_requires_authorization_and_evidence_manifest():
    result = evaluate_real_pilot_request(
        request(
            rag_private_source_requested=True,
            runtime_authorization=None,
            evidence_manifest=None,
        )
    )

    assert result["status"] == BLOCKED
    assert "private_rag_without_authorization" in result["reasons"]
    assert "private_rag_without_evidence_manifest" in result["reasons"]


def test_live_writelab_requires_dedicated_authorization_flags():
    result = evaluate_real_pilot_request(
        request(
            operation="live_writelab",
            source="writelab_live",
            live_writelab_requested=True,
            runtime_authorization=auth(
                allowed_sources=["writelab_live"],
                allowed_operations=["live_writelab"],
            ),
        )
    )

    assert result["status"] == BLOCKED
    assert "live_writelab_without_dedicated_authorization" in result["reasons"]


def test_real_pdf_and_paper_excerpt_without_flags_are_blocked():
    result = evaluate_real_pilot_request(
        request(real_pdf_requested=True, real_paper_excerpt_requested=True)
    )

    assert result["status"] == BLOCKED
    assert "real_pdf_requested_without_authorization" in result["reasons"]
    assert "real_paper_excerpt_requested_without_authorization" in result["reasons"]


def test_citation_without_verified_source_is_not_final_acceptance():
    result = evaluate_real_pilot_request(
        request(citation_source_level="USER_NOTE_LEAD")
    )

    assert result["status"] == NEEDS_SOURCE_VERIFICATION
    assert result["allowed"] is False
    assert result["reasons"] == ["citation_source_not_verified:USER_NOTE_LEAD"]


def test_unverified_citation_does_not_mask_final_acceptance_block():
    result = evaluate_real_pilot_request(
        request(
            citation_source_level="USER_NOTE_LEAD",
            final_acceptance_requested=True,
        )
    )

    assert result["status"] == BLOCKED
    assert "synthetic_offline_candidate_cannot_be_final_acceptance" in result["reasons"]
    assert "citation_source_not_verified:USER_NOTE_LEAD" in result["reasons"]


def test_obsidian_note_cannot_be_promoted_to_verified_source():
    result = evaluate_real_pilot_request(
        request(obsidian_note_as_verified_source=True)
    )

    assert result["status"] == BLOCKED
    assert "obsidian_note_cannot_be_verified_source" in result["reasons"]


def test_synthetic_candidate_cannot_be_final_acceptance():
    result = evaluate_real_pilot_request(
        request(final_acceptance_requested=True)
    )

    assert result["status"] == BLOCKED
    assert "synthetic_offline_candidate_cannot_be_final_acceptance" in result["reasons"]


def test_authorized_metadata_only_zotero_pilot_can_pass_gate():
    result = evaluate_real_pilot_request(request(real_zotero_requested=True))

    assert result["status"] == PASS
    assert result["allowed"] is True
