"""Paper MVP capability map, I/O contracts, and realistic fixtures tests."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = (
    ROOT
    / "ai-workflow-hub"
    / "src"
    / "ai_workflow_hub"
    / "domains"
    / "paper"
    / "fixtures"
)


def test_capability_map_lists_required_capabilities():
    text = (
        ROOT
        / "ai-workflow-hub"
        / "docs"
        / "paper"
        / "PAPER_CAPABILITY_MAP.md"
    ).read_text(encoding="utf-8")

    for capability_id in [
        "paper_structure_diagnosis",
        "section_logic_review",
        "paragraph_function_classification",
        "paragraph_revision_suggestion",
        "citation_risk_detection",
        "literature_fit_suggestion",
        "abstract_keyword_assist",
        "reviewer_style_feedback",
        "revision_note_generation",
        "zotero_metadata_grounding",
        "obsidian_note_grounding",
        "rag_retrieval_grounding",
        "writelab_diagnostic_handoff",
    ]:
        assert capability_id in text


def test_paper_mvp_io_contract_schema_is_valid_json_schema():
    schema = json.loads(
        (ROOT / "schemas" / "paper_mvp_io_contracts.schema.json").read_text(
            encoding="utf-8",
        )
    )

    Draft202012Validator.check_schema(schema)
    assert "PaperCitationEvidence" in schema["properties"]["contracts"]["required"]


def test_realistic_paper_fixtures_are_synthetic_and_safe():
    data = json.loads(
        (FIXTURES / "paper_mvp_realistic_fixtures.json").read_text(encoding="utf-8")
    )
    serialized = json.dumps(data, ensure_ascii=False)

    assert data["fixture_status"] == "synthetic_offline"
    assert "real_zotero" in data["human_required_fixture"]
    for forbidden in [
        "pdf_full_text",
        "writelab_token",
        "private_notes_raw",
        "local_file_path_to_private_pdf",
    ]:
        assert forbidden not in serialized
