from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    HUMAN_REQUIRED,
    PASS,
    SENSITIVE_FIELDS,
    validate_redaction_policy,
    validate_runtime_authorization,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AUTH_SCHEMA = PROJECT_ROOT / "schemas" / "paper_runtime_authorization.schema.json"


def valid_runtime_authorization(**overrides):
    auth = {
        "authorization_id": "auth-real-pilot-a1",
        "task_id": "REAL_PILOT_AUTHORIZATION_GATE_A1",
        "project_id": "dev-frame-opencode",
        "workflow_type": "paper",
        "authorized_by": "module-gpt-reviewer",
        "created_at": "2026-06-15T00:00:00+00:00",
        "expires_at": "2026-06-16T00:00:00+00:00",
        "allowed_sources": ["zotero_metadata", "obsidian_allowlisted_note"],
        "allowed_repo_paths": ["ai-workflow-hub/docs/paper"],
        "allowed_operations": ["real_zotero_metadata"],
        "sensitive_fields": sorted(SENSITIVE_FIELDS),
        "redaction_policy_ref": "redaction-policy-a1",
        "human_gate_ref": "human-gate-a1",
        "evidence_manifest_ref": "manifest-a1",
        "authorization_kind": "human_runtime_authorization",
        "resource_binding": "live_resource",
        "fixture_authorization_reusable_for_real_access": False,
        "live_resource_access_permitted": False,
        "external_runtime_allowed": False,
        "live_writelab_allowed": False,
        "real_zotero_allowed": True,
        "real_obsidian_allowed": False,
        "real_pdf_allowed": False,
        "real_paper_excerpt_allowed": False,
        "preflight_status": "pass",
        "revocation_status": "active",
    }
    auth.update(overrides)
    return auth


def valid_redaction_policy(**overrides):
    policy = {
        "policy_id": "redaction-policy-a1",
        "sensitive_fields_blocked_by_default": True,
        "sensitive_fields": sorted(SENSITIVE_FIELDS),
        "redacted_excerpt_requires_runtime_authorization": True,
        "private_full_text_status": "human_required",
    }
    policy.update(overrides)
    return policy


def test_runtime_authorization_schema_accepts_structured_gate():
    schema = json.loads(AUTH_SCHEMA.read_text(encoding="utf-8"))
    auth = valid_runtime_authorization()

    jsonschema.validate(instance=auth, schema=schema)
    result = validate_runtime_authorization(
        auth,
        task_id="REAL_PILOT_AUTHORIZATION_GATE_A1",
        project_id="dev-frame-opencode",
        operation="real_zotero_metadata",
        source="zotero_metadata",
        repo_path="ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_AUTHORIZATION_GATE.md",
        now=datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc),
    )

    assert result["status"] == PASS
    assert result["allowed"] is True
    assert result["reasons"] == []


def test_runtime_authorization_fails_closed_when_human_gate_missing():
    auth = valid_runtime_authorization(human_gate_ref="")

    result = validate_runtime_authorization(
        auth,
        task_id="REAL_PILOT_AUTHORIZATION_GATE_A1",
        operation="real_zotero_metadata",
        source="zotero_metadata",
        now=datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc),
    )

    assert result["status"] == HUMAN_REQUIRED
    assert result["allowed"] is False
    assert "missing_human_gate_ref" in result["reasons"]


def test_runtime_authorization_requires_authorization_kind():
    auth = valid_runtime_authorization()
    auth.pop("authorization_kind")

    result = validate_runtime_authorization(
        auth,
        task_id="REAL_PILOT_AUTHORIZATION_GATE_A1",
        now=datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc),
    )

    assert result["status"] == HUMAN_REQUIRED
    assert "missing_or_invalid_authorization_kind" in result["reasons"]


def test_runtime_authorization_fails_closed_when_expired_or_mismatched():
    auth = valid_runtime_authorization(
        expires_at="2026-06-14T00:00:00+00:00",
        allowed_operations=["real_obsidian_allowlisted_note"],
    )

    result = validate_runtime_authorization(
        auth,
        task_id="REAL_PILOT_AUTHORIZATION_GATE_A1",
        operation="real_zotero_metadata",
        source="zotero_metadata",
        repo_path="ai-workflow-hub/src/ai_workflow_hub/private.py",
        now=datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc),
    )

    assert result["allowed"] is False
    assert "authorization_expired" in result["reasons"]
    assert "operation_not_allowed" in result["reasons"]
    assert "repo_path_not_allowed" in result["reasons"]


def test_live_runtime_flags_default_to_false_in_fixture_contract():
    auth = valid_runtime_authorization()

    assert auth["external_runtime_allowed"] is False
    assert auth["live_writelab_allowed"] is False
    assert auth["real_pdf_allowed"] is False
    assert auth["real_paper_excerpt_allowed"] is False


def test_redaction_policy_blocks_sensitive_fields_by_default():
    result = validate_redaction_policy(valid_redaction_policy())

    assert result["status"] == PASS
    assert result["allowed"] is True


def test_redaction_policy_fails_closed_when_field_missing():
    policy = valid_redaction_policy(
        sensitive_fields=sorted(SENSITIVE_FIELDS - {"paragraph_text"})
    )

    result = validate_redaction_policy(policy)

    assert result["allowed"] is False
    assert any(reason.startswith("missing_sensitive_fields:") for reason in result["reasons"])
