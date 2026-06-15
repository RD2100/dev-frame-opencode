from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
from typer.testing import CliRunner

from ai_workflow_hub.cli import app
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_authorization_request import (
    build_runtime_authorization_request,
)


runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REQUEST_SCHEMA = (
    PROJECT_ROOT / "schemas" / "paper_real_pilot_runtime_authorization_request.schema.json"
)


def load_schema() -> dict:
    return json.loads(REQUEST_SCHEMA.read_text(encoding="utf-8"))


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
