"""Static contract checks for PaperTaskSpec and paper privacy boundaries.

These tests intentionally read files only. They must not execute paper
workflows, opencode, external services, or graph nodes.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = (
    ROOT
    / "src"
    / "ai_workflow_hub"
    / "domains"
    / "paper"
    / "contracts"
    / "paper_task_spec.schema.json"
)
FIXTURE_PATH = (
    ROOT
    / "src"
    / "ai_workflow_hub"
    / "domains"
    / "paper"
    / "fixtures"
    / "paper_task_spec.sample.yaml"
)
PAPER_RUNTIME_PATH = (
    ROOT / "src" / "ai_workflow_hub" / "context_layer" / "adapters" / "paper_runtime.py"
)
CLI_PATH = ROOT / "src" / "ai_workflow_hub" / "cli.py"

EXPECTED_REQUIRED = [
    "task_id",
    "project_id",
    "paper_id",
    "task_type",
    "input_policy",
    "acceptance_criteria",
]
EXPECTED_ENUMS = {
    "paper_type": {"empirical", "theoretical", "review", "case_study", "mixed_methods"},
    "task_type": {"draft", "revise", "review", "restructure", "citation_check", "abstract"},
    "input_policy": {"context_pack_only", "context_pack_plus_vault", "full_access"},
    "confidentiality": {"public", "private", "sensitive"},
}
EXPECTED_PROPERTIES = {
    "task_id",
    "project_id",
    "paper_id",
    "paper_type",
    "target_journal",
    "chapter",
    "section",
    "task_type",
    "input_policy",
    "constraints",
    "acceptance_criteria",
    "human_required_rules",
    "confidentiality",
}
MOJIBAKE_TOKENS = (
    "\u935e",
    "\u9429",
    "\u5bee",
    "\u7ec0",
    "\u59af",
    "\u9225",
    "\u951f",
    "\ufffd",
)
SENSITIVE_RUNTIME_FIELDS = {"paragraph_text", "writelab_token"}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _load_schema() -> dict:
    return json.loads(_read(SCHEMA_PATH))


def _load_fixture() -> dict:
    return yaml.safe_load(_read(FIXTURE_PATH))


def test_paper_task_spec_schema_shape_is_stable() -> None:
    schema = _load_schema()
    properties = schema["properties"]

    assert schema["title"] == "PaperTaskSpec"
    assert schema["required"] == EXPECTED_REQUIRED
    assert set(properties) == EXPECTED_PROPERTIES
    for field, expected_values in EXPECTED_ENUMS.items():
        assert set(properties[field]["enum"]) == expected_values


def test_paper_task_spec_fixture_matches_schema_contract() -> None:
    schema = _load_schema()
    fixture = _load_fixture()

    assert isinstance(fixture, dict)
    for field in schema["required"]:
        assert field in fixture
    for field, expected_values in EXPECTED_ENUMS.items():
        if field in fixture:
            assert fixture[field] in expected_values
    assert SENSITIVE_RUNTIME_FIELDS.isdisjoint(fixture)


def test_paper_task_spec_user_visible_text_has_no_mojibake() -> None:
    combined = _read(SCHEMA_PATH) + "\n" + _read(FIXTURE_PATH)
    for token in MOJIBAKE_TOKENS:
        assert token not in combined


def test_persistent_state_redaction_contract_names_sensitive_fields() -> None:
    runtime_source = _read(PAPER_RUNTIME_PATH)

    assert "_SENSITIVE_FIELDS" in runtime_source
    assert "redact_state" in runtime_source
    assert "_save_state_safe" in runtime_source
    for field in SENSITIVE_RUNTIME_FIELDS:
        assert field in runtime_source


def test_report_and_evidence_redaction_contract_names_sensitive_fields() -> None:
    cli_source = _read(CLI_PATH)

    assert "def _deep_redact" in cli_source
    assert "_SENSITIVE_KEYS" in cli_source
    assert '"evidence_manifest": _deep_redact' in cli_source
    assert '"ledger": _deep_redact' in cli_source
    for field in SENSITIVE_RUNTIME_FIELDS:
        assert field in cli_source

