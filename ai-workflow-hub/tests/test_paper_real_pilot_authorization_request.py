from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import jsonschema
import pytest
from typer.testing import CliRunner

from ai_workflow_hub.cli import app
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_authorization_request import (
    build_human_runtime_authorization_decision,
    build_runtime_authorization_request,
)
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    evaluate_real_pilot_request,
    validate_runtime_authorization,
)


runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REQUEST_SCHEMA = (
    PROJECT_ROOT / "schemas" / "paper_real_pilot_runtime_authorization_request.schema.json"
)
DECISION_SCHEMA = (
    PROJECT_ROOT
    / "schemas"
    / "paper_real_pilot_human_runtime_authorization_decision.schema.json"
)


def load_schema() -> dict:
    return json.loads(REQUEST_SCHEMA.read_text(encoding="utf-8"))


def load_decision_schema() -> dict:
    return json.loads(DECISION_SCHEMA.read_text(encoding="utf-8"))


def test_authorization_request_schema_valid_and_not_authorization():
    request = build_runtime_authorization_request(
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=request, schema=load_schema())
    assert request["request_status"] == "RUNTIME_AUTHORIZATION_REQUIRED"
    assert request["request_is_authorization"] is False
    assert request["real_pilot_ready"] is False
    assert request["final_acceptance_claimed"] is False
    assert "runtime_authorization_issued" in request["non_claims"]


def test_authorization_request_defaults_to_zotero_metadata_only():
    request = build_runtime_authorization_request()

    assert request["requested_pilot_stage"] == "zotero_metadata_only"
    assert request["requested_sources"] == ["zotero_metadata"]
    assert request["requested_operations"] == ["real_zotero_metadata"]
    assert request["default_recommended_decision"] == "APPROVE_METADATA_ONLY_ZOTERO_PILOT"


def test_authorization_request_blocks_non_zotero_resources_until_approval():
    request = build_runtime_authorization_request()

    assert request["live_resource_access_permitted"] is False
    assert request["real_zotero_allowed"] is False
    assert request["real_obsidian_allowed"] is False
    assert request["real_pdf_allowed"] is False
    assert request["real_paper_excerpt_allowed"] is False
    assert request["live_writelab_allowed"] is False
    assert request["external_runtime_allowed"] is False


def test_authorization_request_forbids_raw_private_payload_outputs():
    request = build_runtime_authorization_request()

    blocked = set(request["redaction_policy"]["blocked_fields"])
    assert "zotero_attachment_path" in blocked
    assert "paragraph_text" in blocked
    assert "full_text" in blocked
    assert "pdf_text" in blocked
    assert "writelab_token" in blocked
    assert "matched_text" in blocked
    assert request["redaction_policy"]["private_full_text_status"] == "blocked"


def test_authorization_request_records_agent_acceptance_rules_but_not_runtime_auth():
    request = build_runtime_authorization_request()

    assert request["agent_acceptance_rules"]["rules_ready"] is True
    assert request["agent_acceptance_rules"]["real_resource_authorization_granted"] is False
    assert request["request_is_authorization"] is False


def test_authorization_request_agent_acceptance_rules_are_closed_shape():
    request = build_runtime_authorization_request()
    schema = load_schema()
    jsonschema.validate(instance=request, schema=schema)

    forged_grant = json.loads(json.dumps(request))
    forged_grant["agent_acceptance_rules"]["real_resource_authorization_granted"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=forged_grant, schema=schema)

    raw_runtime_hint = json.loads(json.dumps(request))
    raw_runtime_hint["agent_acceptance_rules"]["runtime_authorization_ref"] = (
        "runtime-authorization-must-not-come-from-agent-acceptance-rules"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_runtime_hint, schema=schema)


def test_authorization_request_cli_emits_schema_valid_json():
    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-authorization-request"],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    request = json.loads(result.output)
    jsonschema.validate(instance=request, schema=load_schema())
    assert request["requested_sources"] == ["zotero_metadata"]


def test_authorization_request_cli_can_write_artifact(tmp_path):
    output = tmp_path / "paper-real-pilot-runtime-authorization-request.json"

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-authorization-request", "--output", str(output)],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_request = json.loads(result.output)
    file_request = json.loads(output.read_text(encoding="utf-8"))
    assert file_request == stdout_request
    jsonschema.validate(instance=file_request, schema=load_schema())


def test_human_authorization_decision_schema_valid_and_metadata_only():
    decision = build_human_runtime_authorization_decision(
        generated_at="2026-06-15T00:00:00+00:00",
        authorized_by="user_chat_authorization",
    )

    jsonschema.validate(instance=decision, schema=load_decision_schema())
    assert decision["decision_status"] == "APPROVED_METADATA_ONLY_ZOTERO_PILOT"
    assert decision["authorization_granted"] is True
    assert decision["approved_sources"] == ["zotero_metadata"]
    assert decision["approved_operations"] == ["real_zotero_metadata"]
    assert decision["real_pilot_execution_started"] is False
    assert decision["final_acceptance_claimed"] is False


def test_human_authorization_decision_runtime_authorization_is_closed_shape():
    decision = build_human_runtime_authorization_decision(
        generated_at="2026-06-15T00:00:00+00:00",
    )
    schema = load_decision_schema()
    jsonschema.validate(instance=decision, schema=schema)

    raw_payload = json.loads(json.dumps(decision))
    raw_payload["runtime_authorization"]["paragraph_text"] = (
        "Raw paper text must not be accepted in RuntimeAuthorization decisions"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_payload, schema=schema)


def test_human_authorization_decision_agent_acceptance_rules_are_closed_shape():
    decision = build_human_runtime_authorization_decision(
        generated_at="2026-06-15T00:00:00+00:00",
    )
    schema = load_decision_schema()
    jsonschema.validate(instance=decision, schema=schema)

    forged_grant = json.loads(json.dumps(decision))
    forged_grant["agent_acceptance_rules"]["real_resource_authorization_granted"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=forged_grant, schema=schema)

    raw_runtime_hint = json.loads(json.dumps(decision))
    raw_runtime_hint["agent_acceptance_rules"]["runtime_authorization_ref"] = (
        "runtime-authorization-must-not-come-from-agent-acceptance-rules"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_runtime_hint, schema=schema)


def test_human_authorization_decision_runtime_authorization_passes_gate():
    decision = build_human_runtime_authorization_decision(
        generated_at="2026-06-15T00:00:00+00:00",
    )
    auth = decision["runtime_authorization"]

    result = validate_runtime_authorization(
        auth,
        task_id="PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
        project_id="dev-frame-opencode",
        operation="real_zotero_metadata",
        source="zotero_metadata",
        repo_path="ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_PREAUTH_PACKET.md",
        now=datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc),
    )

    assert result["allowed"] is True
    assert result["status"] == "PASS"
    assert result["reasons"] == []


def test_human_authorization_decision_allows_only_real_zotero_metadata_request():
    decision = build_human_runtime_authorization_decision(
        generated_at="2026-06-15T00:00:00+00:00",
    )
    auth = decision["runtime_authorization"]
    redaction_policy = {
        "policy_id": "paper-real-pilot-zotero-metadata-redaction-a1",
        "sensitive_fields_blocked_by_default": True,
        "sensitive_fields": auth["sensitive_fields"],
        "redacted_excerpt_requires_runtime_authorization": True,
        "private_full_text_status": "human_required",
    }
    evidence_manifest = {
        "manifest_id": "paper-real-pilot-zotero-metadata-evidence-manifest-a1",
        "task_id": "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
        "runtime_authorization_ref": auth["authorization_id"],
        "source_records": [],
        "retrieval_records": [],
        "redaction_records": [],
        "commands_run": [],
        "tests_run": [],
        "artifacts_generated": [],
        "raw_sensitive_fields_absent": True,
        "contains_real_private_content": False,
        "contains_live_writelab_payload": False,
        "reviewer_required": True,
    }

    allowed = evaluate_real_pilot_request(
        {
            "task_id": "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
            "project_id": "dev-frame-opencode",
            "operation": "real_zotero_metadata",
            "source": "zotero_metadata",
            "repo_path": "ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_PREAUTH_PACKET.md",
            "runtime_authorization": auth,
            "redaction_policy": redaction_policy,
            "evidence_manifest": evidence_manifest,
            "real_zotero_requested": True,
        }
    )
    blocked_pdf = evaluate_real_pilot_request(
        {
            "task_id": "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
            "project_id": "dev-frame-opencode",
            "operation": "real_pdf_metadata",
            "source": "zotero_metadata",
            "repo_path": "ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_PREAUTH_PACKET.md",
            "runtime_authorization": auth,
            "redaction_policy": redaction_policy,
            "evidence_manifest": evidence_manifest,
            "real_pdf_requested": True,
        }
    )

    assert allowed["status"] == "PASS"
    assert allowed["allowed"] is True
    assert blocked_pdf["status"] == "BLOCKED"
    assert "real_pdf_requested_without_authorization" in blocked_pdf["reasons"]


def test_human_authorization_decision_cli_can_write_artifact(tmp_path):
    output = tmp_path / "paper-real-pilot-human-runtime-authorization-decision.json"

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            [
                "paper",
                "real-pilot-authorize-metadata",
                "--authorized-by",
                "user_chat_authorization",
                "--output",
                str(output),
            ],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_decision = json.loads(result.output)
    file_decision = json.loads(output.read_text(encoding="utf-8"))
    assert file_decision == stdout_decision
    jsonschema.validate(instance=file_decision, schema=load_decision_schema())
    assert file_decision["runtime_authorization"]["real_zotero_allowed"] is True
    assert file_decision["runtime_authorization"]["real_pdf_allowed"] is False
