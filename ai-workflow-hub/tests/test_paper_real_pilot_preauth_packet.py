from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
import pytest
from typer.testing import CliRunner

from ai_workflow_hub.cli import app
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    build_fixture_runtime_authorization,
    evaluate_real_pilot_request,
)
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_preauth import (
    REVIEWER_VERDICTS,
    build_preauth_packet,
)


runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKET_SCHEMA = PROJECT_ROOT / "schemas" / "paper_real_pilot_preauth_packet.schema.json"


def load_schema() -> dict:
    return json.loads(PACKET_SCHEMA.read_text(encoding="utf-8"))


def test_preauth_packet_schema_valid_and_non_live():
    packet = build_preauth_packet(generated_at="2026-06-15T00:00:00+00:00")

    jsonschema.validate(instance=packet, schema=load_schema())
    assert packet["preauth_status"] == "PREAUTH_PACKET_READY"
    assert packet["workflow_type"] == "paper"
    assert packet["human_runtime_authorization_required"] is True
    assert packet["agent_acceptance_rules_required"] is True
    assert packet["fixture_authorization_reusable_for_real_access"] is False
    assert packet["live_resource_access_permitted"] is False
    assert packet["external_runtime_allowed"] is False
    assert "final_governance_acceptance" in packet["non_claims"]


def test_preauth_packet_contains_required_pilot_scenarios():
    packet = build_preauth_packet()
    scenario_names = {scenario["name"] for scenario in packet["pilot_scenario_matrix"]}

    jsonschema.validate(instance=packet, schema=load_schema())
    assert scenario_names == {
        "zotero_metadata_only_pilot",
        "obsidian_allowlisted_note_pilot",
        "rag_retrieval_evidence_pilot",
        "redacted_paper_excerpt_pilot",
        "live_writelab_pilot",
    }
    for scenario in packet["pilot_scenario_matrix"]:
        assert scenario["redaction_required"] is True
        assert scenario["evidence_manifest_required"] is True
        assert scenario["reviewer_verdict_required"] is True
        assert scenario["agent_acceptance_rule_required"] is True
        assert scenario["blocking_conditions"]

    live_grant = json.loads(json.dumps(packet))
    live_grant["pilot_scenario_matrix"][0]["live_resource_access_permitted"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=live_grant, schema=load_schema())

    missing_redaction = json.loads(json.dumps(packet))
    missing_redaction["pilot_scenario_matrix"][0]["redaction_required"] = False
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=missing_redaction, schema=load_schema())


def test_preauth_packet_has_agent_acceptance_rule_handoff():
    packet = build_preauth_packet()
    rule_ids = {rule["rule_id"] for rule in packet["agent_acceptance_rule_handoff"]}

    assert "paper-real-pilot-runtime-authorization-required" in rule_ids
    assert "paper-real-pilot-fixture-auth-cannot-authorize-real-access" in rule_ids
    assert "paper-real-pilot-sensitive-fields-absent" in rule_ids


def test_preauth_packet_reviewer_verdict_template_is_constrained():
    packet = build_preauth_packet()
    verdict_template = packet["reviewer_verdict_template"]

    jsonschema.validate(instance=packet, schema=load_schema())
    assert verdict_template["verdict"] == "HUMAN_REQUIRED"
    assert verdict_template["allowed_verdicts"] == REVIEWER_VERDICTS
    assert "APPROVED_FOR_LIVE_WRITELAB_PILOT" in verdict_template["allowed_verdicts"]
    assert verdict_template["approved_sources"] == []
    assert verdict_template["approved_operations"] == []

    premature_approval = json.loads(json.dumps(packet))
    premature_approval["reviewer_verdict_template"]["verdict"] = (
        "APPROVED_FOR_METADATA_ONLY_PILOT"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=premature_approval, schema=load_schema())

    live_grant = json.loads(json.dumps(packet))
    live_grant["reviewer_verdict_template"]["live_resource_access_permitted"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=live_grant, schema=load_schema())


def test_preauth_human_authorization_template_is_closed_shape():
    packet = build_preauth_packet()
    schema = load_schema()
    jsonschema.validate(instance=packet, schema=schema)

    raw_payload = json.loads(json.dumps(packet))
    raw_payload["human_runtime_authorization_request_template"]["paragraph_text"] = (
        "Raw paper text must not be accepted in authorization templates"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_payload, schema=schema)

    premature_live_access = json.loads(json.dumps(packet))
    premature_live_access["human_runtime_authorization_request_template"][
        "live_resource_access_permitted"
    ] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=premature_live_access, schema=schema)


def test_preauth_cli_emits_schema_valid_json():
    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-preauth"],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    packet = json.loads(result.output)
    jsonschema.validate(instance=packet, schema=load_schema())
    assert packet["preauth_status"] == "PREAUTH_PACKET_READY"


def test_preauth_cli_can_write_artifact(tmp_path):
    output = tmp_path / "paper-real-pilot-preauth-packet.json"

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-preauth", "--output", str(output)],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_packet = json.loads(result.output)
    file_packet = json.loads(output.read_text(encoding="utf-8"))
    assert file_packet == stdout_packet
    jsonschema.validate(instance=file_packet, schema=load_schema())


def test_fixture_authorization_cannot_authorize_real_zotero_access():
    result = evaluate_real_pilot_request(
        {
            "task_id": "PAPER_REAL_PILOT_PREAUTH_PACKET_A1",
            "project_id": "dev-frame-opencode",
            "operation": "real_zotero_metadata",
            "source": "zotero_metadata",
            "repo_path": "ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_PREAUTH_PACKET.md",
            "runtime_authorization": build_fixture_runtime_authorization(),
            "redaction_policy": {
                "policy_id": "fixture-redaction-policy-a1",
                "sensitive_fields_blocked_by_default": True,
                "sensitive_fields": [
                    "paragraph_text",
                    "full_text",
                    "private_note_raw",
                    "pdf_text",
                    "matched_text",
                    "text_span",
                    "writelab_token",
                    "Authorization header",
                    "zotero_attachment_path",
                    "obsidian_absolute_path",
                    "user_identifier",
                ],
                "redacted_excerpt_requires_runtime_authorization": True,
                "private_full_text_status": "human_required",
            },
            "evidence_manifest": {
                "manifest_id": "fixture-evidence-manifest-a1",
                "task_id": "PAPER_REAL_PILOT_PREAUTH_PACKET_A1",
                "runtime_authorization_ref": "fixture-auth-real-pilot-dry-run-a1",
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
            },
            "real_zotero_requested": True,
        }
    )

    assert result["status"] == "BLOCKED"
    assert "real_resource_requires_human_runtime_authorization" in result["reasons"]
    assert "real_resource_requires_live_resource_binding" in result["reasons"]
    assert "live_resource_access_not_permitted" in result["reasons"]
