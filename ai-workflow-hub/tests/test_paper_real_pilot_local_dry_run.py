from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
from typer.testing import CliRunner

from ai_workflow_hub.cli import app
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    build_local_dry_run_report,
)


runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_SCHEMA = PROJECT_ROOT / "schemas" / "paper_real_pilot_local_dry_run_report.schema.json"


def load_schema() -> dict:
    return json.loads(REPORT_SCHEMA.read_text(encoding="utf-8"))


def test_local_dry_run_default_report_is_schema_valid_and_non_final():
    report = build_local_dry_run_report(generated_at="2026-06-15T00:00:00+00:00")

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["dry_run_status"] == "PASS_LOCAL_DRY_RUN"
    assert report["gate_result"]["allowed"] is True
    assert report["privacy_boundary"]["real_zotero_accessed"] is False
    assert report["privacy_boundary"]["live_writelab_called"] is False
    assert report["final_acceptance_boundary"]["final_acceptance_claimed"] is False
    assert report["final_acceptance_boundary"]["real_pilot_ready"] is False
    assert report["agent_acceptance_rules"]["module"] == "agent-acceptance"
    assert (
        report["agent_acceptance_rules"]["task_spec"]
        == "AGENT_ACCEPTANCE_PAPER_REAL_PILOT_RULES_A1"
    )
    assert report["agent_acceptance_rules"]["rules_ready"] is True
    assert report["agent_acceptance_rules"]["real_resource_authorization_granted"] is False
    assert report["agent_acceptance_rule_required_before_real_pilot"] is True
    assert (
        report["schema_interface_dependency"][
            "agent_acceptance_rules_synced_for_local_dry_run"
        ]
        is True
    )
    assert (
        report["schema_interface_dependency"]["real_resource_authorization_required"]
        is True
    )


def test_local_dry_run_cli_emits_schema_valid_json():
    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-dry-run"],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    report = json.loads(result.output)
    jsonschema.validate(instance=report, schema=load_schema())
    assert report["validation_mode"] == "local_fixture_only"
    assert report["dry_run_status"] == "PASS_LOCAL_DRY_RUN"
    assert report["agent_acceptance_rules"]["rules_ready"] is True
    assert report["agent_acceptance_rules"]["real_resource_authorization_granted"] is False


def test_local_dry_run_cli_can_write_artifact(tmp_path):
    output = tmp_path / "paper-real-pilot-local-dry-run.json"

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-dry-run", "--output", str(output)],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_report = json.loads(result.output)
    file_report = json.loads(output.read_text(encoding="utf-8"))
    assert file_report == stdout_report
    jsonschema.validate(instance=file_report, schema=load_schema())


def test_local_dry_run_missing_authorization_fails_closed():
    report = build_local_dry_run_report(scenario="missing-authorization")

    assert report["dry_run_status"] == "BLOCKED"
    assert "real_zotero_requested_without_authorization" in report["gate_result"]["reasons"]
    assert report["privacy_boundary"]["real_zotero_accessed"] is False
    assert report["agent_acceptance_rules"]["rules_ready"] is True


def test_local_dry_run_live_writelab_remains_blocked():
    report = build_local_dry_run_report(scenario="live-writelab-blocked")

    assert report["dry_run_status"] == "BLOCKED"
    assert "live_writelab_without_dedicated_authorization" in report["gate_result"]["reasons"]
    assert report["privacy_boundary"]["live_writelab_called"] is False


def test_local_dry_run_private_rag_requires_manifest():
    report = build_local_dry_run_report(scenario="private-rag-blocked-without-manifest")

    assert report["dry_run_status"] == "BLOCKED"
    assert "private_rag_without_evidence_manifest" in report["gate_result"]["reasons"]
    assert report["evidence_manifest"] is None


def test_local_dry_run_unverified_citation_needs_verification():
    report = build_local_dry_run_report(scenario="unverified-citation")

    assert report["dry_run_status"] == "NEEDS_VERIFICATION"
    assert report["gate_result"]["reasons"] == [
        "citation_source_not_verified:USER_NOTE_LEAD",
    ]


def test_local_dry_run_synthetic_final_acceptance_is_blocked():
    report = build_local_dry_run_report(scenario="final-acceptance-blocked")

    assert report["dry_run_status"] == "BLOCKED"
    assert (
        "synthetic_offline_candidate_cannot_be_final_acceptance"
        in report["gate_result"]["reasons"]
    )
    assert report["final_acceptance_boundary"]["local_dry_run_is_final_acceptance"] is False


def test_local_dry_run_rejects_unknown_scenario():
    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-pilot-dry-run", "--scenario", "unknown"],
        )

    assert result.exit_code == 1
    assert "Invalid scenario" in result.output
