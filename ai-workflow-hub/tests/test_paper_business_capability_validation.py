"""Paper business capability validation matrix.

This is a synthetic/offline evidence index. It does not execute live OpenCode,
daemon workers, ChatGPT/CDP, WriteLab, or cloud services.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
from typer.testing import CliRunner

from ai_workflow_hub.cli import (
    app,
    _build_paper_business_validation_report,
    _build_paper_reviewer_pack,
    _deep_redact,
    _paper_is_final_acceptance,
)


runner = CliRunner()
REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS = REPO_ROOT / "tests"
REPORT_SCHEMA = PROJECT_ROOT / "schemas" / "paper_business_validation_report.schema.json"

BUSINESS_COMMANDS = (
    "business-validate",
    "create",
    "run",
    "go",
    "resume",
    "status",
    "list",
    "ledger",
    "evidence",
    "validate",
    "report",
    "audit",
    "verify",
    "checkpoint",
    "verify-chain",
)

OFFLINE_EVIDENCE_MATRIX = {
    "create": ("test_paper_cli.py", "test_create_success"),
    "run": ("test_paper_cli.py", "test_run_completed_success"),
    "go": ("test_paper_a19_safe_e2e.py", "test_go_creates_run_human_required"),
    "resume": ("test_paper_a19_safe_e2e.py", "test_resume_approved"),
    "status": ("test_paper_a19_safe_e2e.py", "test_status_after_lifecycle"),
    "list": ("test_paper_a19_safe_e2e.py", "test_list_shows_run"),
    "ledger": ("test_paper_a19_safe_e2e.py", "test_ledger_after_resume"),
    "evidence": ("test_paper_a19_safe_e2e.py", "test_evidence_after_resume"),
    "validate": ("test_paper_a19_safe_e2e.py", "test_validate_after_resume"),
    "report": ("test_paper_a23_closeout_report.py", "TestA23ReportJson"),
    "reviewer-pack-boundary": (
        "test_paper_a23b_closeout_hardening.py",
        "TestA23BReviewerPackBoundary",
    ),
    "audit": ("test_paper_a25_audit_package.py", "paper audit CLI"),
    "audit-privacy-hard-gate": (
        "test_paper_a26_audit_hardening.py",
        "TestA26SensitivePayloadGuard",
    ),
    "verify": ("test_paper_a28_verify_command.py", "End-to-end verifier command"),
    "checkpoint": ("test_paper_a34_external_checkpoint.py", "paper checkpoint"),
    "checkpoint-strict": (
        "test_paper_a35_checkpoint_strict_verify.py",
        "checkpoint --verify",
    ),
    "verify-chain": (
        "test_paper_a32_anchor_chain_verify.py",
        "verify-chain command",
    ),
    "graph-offline": ("test_paper_graph.py", "offline_mode"),
    "writelab-adapter-offline": ("test_writelab_adapter.py", "TestDryRun"),
    "writelab-client-authorization": (
        "test_writelab_client.py",
        "TestRuntimeAuthorization",
    ),
}


def _load_report_schema() -> dict:
    assert REPORT_SCHEMA.exists(), f"missing schema: {REPORT_SCHEMA}"
    return json.loads(REPORT_SCHEMA.read_text(encoding="utf-8"))


def _read_test(name: str) -> str:
    path = TESTS / name
    assert path.exists(), f"missing evidence test file: {name}"
    return path.read_text(encoding="utf-8", errors="replace")


def test_paper_business_commands_are_user_visible():
    result = runner.invoke(app, ["paper", "--help"])

    assert result.exit_code == 0
    assert "Paper review workflow" in result.output
    for command in BUSINESS_COMMANDS:
        assert command in result.output


def test_business_validation_report_matches_machine_schema():
    report = _build_paper_business_validation_report(
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=_load_report_schema())
    assert report["validation_mode"] == "synthetic_offline"
    assert report["candidate_status"] == "BUSINESS_CAPABILITY_VALIDATION_CANDIDATE"
    assert report["runtime_authorization_required_for_real_content"] is True
    gate = report["sd07_governance_gate"]
    assert gate["gate_id"] == "SD-07"
    assert gate["task_spec_id"] == "TS-OPENCODE-PAPER-SD07-REPORT-UX"
    assert gate["gate_status"] == "visible_candidate_gate"
    assert gate["candidate_evidence_only"] is True
    assert (
        gate["real_paper_content_status"]
        == "blocked_until_fresh_runtime_authorization"
    )
    assert gate["live_writelab_status"] == "blocked_until_dedicated_pilot_taskspec"
    assert gate["fresh_runtime_authorization_required"] is True
    assert gate["dedicated_pilot_taskspec_required_for_live_writelab"] is True
    progress = report["real_pilot_progress"]
    assert progress["offline_mvp_candidate_ready"] is True
    assert progress["real_pilot_authorization_gate_ready"] is True
    assert progress["local_real_pilot_dry_run_ready"] is True
    assert progress["real_pilot_preauth_packet_ready"] is True
    assert progress["agent_acceptance_paper_real_pilot_rules_ready"] is True
    assert progress["local_only_dry_run_after_agent_acceptance_ready"] is True
    assert progress["runtime_authorization_request_ready"] is True
    assert progress["human_runtime_authorization_decision_ready"] is True
    assert progress["real_zotero_metadata_only_pilot_entrypoint_ready"] is True
    assert progress["real_private_source_access_blocked"] is True
    assert progress["live_writelab_blocked"] is True
    assert progress["final_acceptance_not_claimed"] is True
    assert progress["agent_acceptance_rule_required_before_real_pilot"] is True
    assert report["paper_capability_map_status"] == "candidate_ready"
    assert report["citation_integrity_gate_status"] == "candidate_ready"
    assert report["zotero_metadata_adapter_status"] == "fixture_only_candidate"
    assert report["obsidian_note_adapter_status"] == "fixture_only_candidate"
    assert report["rag_evidence_contract_status"] == "candidate_ready"
    assert report["writelab_diagnostic_boundary_status"] == "fixture_or_mock_only"
    assert (
        report["privacy_boundary_status"]
        == "private_sources_blocked_without_authorization"
    )
    assert report["human_authorization_required_for_private_sources"] is True
    assert report["command_chain"] == [
        "paper create",
        "paper run",
        "paper go",
        "paper resume",
        "paper status",
        "paper list",
        "paper ledger",
        "paper evidence",
        "paper validate",
        "paper report",
        "paper audit",
        "paper verify",
        "paper checkpoint",
        "paper verify-chain",
    ]
    assert report["privacy_boundary"]["contains_real_paper_full_text"] is False
    assert report["privacy_boundary"]["contains_live_writelab_payload"] is False
    assert report["final_acceptance_boundary"][
        "candidate_evidence_is_final_acceptance"
    ] is False
    assert report["final_acceptance_boundary"][
        "reviewer_pack_is_final_verdict"
    ] is False
    assert report["final_acceptance_boundary"][
        "workflow_report_is_final_verdict"
    ] is False
    assert report["final_acceptance_boundary"][
        "audit_zip_validation_is_final_acceptance"
    ] is False
    assert report["final_acceptance_boundary"][
        "test_summary_is_final_acceptance"
    ] is False


def test_business_validation_cli_emits_schema_valid_json():
    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "business-validate"],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    report = json.loads(result.output)
    jsonschema.validate(instance=report, schema=_load_report_schema())
    serialized = json.dumps(report, ensure_ascii=False)
    for raw in [
        "RAW_BUSINESS_SECRET",
        "writelab_token_value",
        "live matched text payload",
    ]:
        assert raw not in serialized
    assert report["known_gaps"]
    assert any("No real paper" in gap for gap in report["known_gaps"])
    assert any("No live WriteLab" in gap for gap in report["known_gaps"])
    assert any("Real Zotero" in gap for gap in report["known_gaps"])
    assert report["sd07_governance_gate"]["gate_id"] == "SD-07"
    assert report["sd07_governance_gate"]["candidate_evidence_only"] is True
    assert report["real_pilot_progress"]["local_real_pilot_dry_run_ready"] is True
    assert (
        report["real_pilot_progress"]["agent_acceptance_paper_real_pilot_rules_ready"]
        is True
    )
    assert report["real_pilot_progress"]["runtime_authorization_request_ready"] is True
    assert (
        report["real_pilot_progress"]["human_runtime_authorization_decision_ready"]
        is True
    )
    assert (
        report["real_pilot_progress"][
            "real_zotero_metadata_only_pilot_entrypoint_ready"
        ]
        is True
    )


def test_business_validation_cli_can_write_artifact(tmp_path):
    output = tmp_path / "paper-business-validation.json"

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "business-validate", "--output", str(output)],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_report = json.loads(result.output)
    file_report = json.loads(output.read_text(encoding="utf-8"))
    assert file_report == stdout_report
    jsonschema.validate(instance=file_report, schema=_load_report_schema())


def test_offline_business_capability_evidence_matrix_is_present():
    for capability, (test_file, marker) in OFFLINE_EVIDENCE_MATRIX.items():
        text = _read_test(test_file)
        assert marker in text, f"{capability} evidence marker missing: {marker}"


def test_business_capability_boundary_contracts_are_non_final_and_redacted():
    raw_report = {
        "run_id": "paper-business-validation",
        "task_id": "task-business-validation",
        "run_status": "completed",
        "acceptance": {
            "status": "needs_more_evidence",
            "reasons": ["summary says ACCEPTED but paragraph_text: RAW_BUSINESS_SECRET"],
        },
        "evidence_manifest": {
            "file_count": 2,
            "privacy_attestation": {
                "no_full_text": True,
                "no_api_keys": True,
                "no_personal_identity": True,
            },
        },
    }
    report = _deep_redact(raw_report)
    state = {
        "human_required": True,
        "runtime_authorization": {
            "authorization_id": "auth-business-validation",
            "preflight_status": "pass",
            "human_gate_ref": "human-gate-business-validation",
            "data_policy": {
                "paper_sensitive_input": "synthetic_or_explicit_allow",
                "allowed_sensitive_fields": ["paragraph_text"],
                "redaction_required": True,
            },
        },
    }

    pack = _build_paper_reviewer_pack(
        state=state,
        report=report,
        artifact_chain=[{"path": "state.json", "sha256": "0" * 64}],
        warnings_list=[],
    )
    serialized = json.dumps(pack, ensure_ascii=False)

    assert "RAW_BUSINESS_SECRET" not in json.dumps(report, ensure_ascii=False)
    assert "RAW_BUSINESS_SECRET" not in serialized
    assert pack["privacy_scan"]["passed"] is True
    assert pack["workflow_final_acceptance"] is False
    assert pack["reviewer_pack_is_final_verdict"] is False
    assert pack["workflow_report_is_final_verdict"] is False
    assert pack["summary_is_non_authoritative"] is True
    assert pack["cannot_claim_final_success"] is True
    assert pack["manual_review_required"] is True


def test_final_acceptance_requires_exact_accepted_status():
    assert _paper_is_final_acceptance("accepted") is True
    for status in (
        "completed",
        "accepted_with_limitation",
        "needs_more_evidence",
        "human_required",
        "blocked",
        "failed",
    ):
        assert _paper_is_final_acceptance(status) is False
