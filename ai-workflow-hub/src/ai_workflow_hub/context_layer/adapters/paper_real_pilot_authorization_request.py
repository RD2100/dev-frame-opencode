"""RuntimeAuthorization request packet for a future paper real pilot.

This module is local-only. It builds a machine-checkable request for human
approval and does not grant or exercise real Zotero, Obsidian, PDF, RAG, or
WriteLab access.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .paper_real_pilot_gate import AGENT_ACCEPTANCE_RULES_READY

REQUEST_STATUS = "RUNTIME_AUTHORIZATION_REQUIRED"
REQUESTED_PILOT_STAGE = "zotero_metadata_only"

ZOTERO_METADATA_SENSITIVE_FIELDS = [
    "zotero_attachment_path",
    "user_identifier",
]

HUMAN_DECISION_OPTIONS = [
    "APPROVE_METADATA_ONLY_ZOTERO_PILOT",
    "REQUEST_MORE_REDACTION_DETAIL",
    "REQUEST_NARROWER_SCOPE",
    "REJECT_REAL_PILOT",
]


def _utc_now_text() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_runtime_authorization_request(
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a request packet for a Zotero metadata-only real pilot."""
    created_at = generated_at or _utc_now_text()
    return {
        "profile": "paper_real_pilot_runtime_authorization_request",
        "schema_version": "1.0",
        "request_id": "paper-real-pilot-runtime-authorization-request-a1",
        "task_id": "PAPER_REAL_PILOT_RUNTIME_AUTHORIZATION_REQUEST_A1",
        "project_id": "dev-frame-opencode",
        "workflow_type": "paper",
        "created_at": created_at,
        "request_status": REQUEST_STATUS,
        "requested_pilot_stage": REQUESTED_PILOT_STAGE,
        "requested_sources": ["zotero_metadata"],
        "requested_operations": ["real_zotero_metadata"],
        "requested_repo_paths": ["ai-workflow-hub/docs/paper"],
        "authorization_kind": "human_runtime_authorization",
        "resource_binding": "live_resource",
        "live_resource_access_permitted": False,
        "real_zotero_allowed": False,
        "real_obsidian_allowed": False,
        "real_pdf_allowed": False,
        "real_paper_excerpt_allowed": False,
        "live_writelab_allowed": False,
        "external_runtime_allowed": False,
        "sensitive_fields": ZOTERO_METADATA_SENSITIVE_FIELDS,
        "redaction_policy": {
            "policy_id": "paper-real-pilot-zotero-metadata-redaction-a1",
            "sensitive_fields_blocked_by_default": True,
            "blocked_fields": [
                "zotero_attachment_path",
                "paragraph_text",
                "full_text",
                "pdf_text",
                "private_note_raw",
                "matched_text",
                "text_span",
                "writelab_token",
                "Authorization header",
            ],
            "allowed_output_fields": [
                "citation_key",
                "title",
                "creators",
                "year",
                "doi",
                "url",
                "item_type",
            ],
            "private_full_text_status": "blocked",
        },
        "evidence_manifest_required": True,
        "evidence_manifest_requirements": [
            "runtime_authorization_ref",
            "source_records",
            "retrieval_records",
            "redaction_records",
            "commands_run",
            "tests_run",
            "artifacts_generated",
            "raw_sensitive_fields_absent",
            "contains_real_private_content=false",
            "contains_live_writelab_payload=false",
        ],
        "reviewer_verdict_required": True,
        "reviewer_verdict_options": HUMAN_DECISION_OPTIONS,
        "default_recommended_decision": "APPROVE_METADATA_ONLY_ZOTERO_PILOT",
        "expiration_required": True,
        "revocation_required": True,
        "agent_acceptance_rules": dict(AGENT_ACCEPTANCE_RULES_READY),
        "request_is_authorization": False,
        "real_pilot_ready": False,
        "final_acceptance_claimed": False,
        "non_claims": [
            "runtime_authorization_issued",
            "real_pilot_ready",
            "real_zotero_access_ready",
            "real_obsidian_ready",
            "real_pdf_or_full_text_ready",
            "private_rag_ready",
            "live_writelab_ready",
            "final_governance_acceptance",
        ],
        "blocked_until_human_approval": [
            "live_resource_access_permitted",
            "real_zotero_allowed",
            "preflight_status=pass",
            "revocation_status=active",
            "human_gate_ref",
            "reviewer_verdict_ref",
            "evidence_manifest_ref",
            "expires_at",
        ],
    }
