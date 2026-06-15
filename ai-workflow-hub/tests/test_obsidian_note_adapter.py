"""Obsidian markdown fixture adapter candidate tests."""

import json
from pathlib import Path

from ai_workflow_hub.context_layer.adapters.obsidian_note_adapter import (
    load_obsidian_note_fixture,
)

FIXTURES = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "ai_workflow_hub"
    / "domains"
    / "paper"
    / "fixtures"
)


def test_obsidian_fixture_is_user_note_lead():
    result = load_obsidian_note_fixture(FIXTURES / "obsidian_note_sample.md")

    assert result["obsidian_status"] == "FIXTURE_ONLY"
    assert result["source_level"] == "USER_NOTE_LEAD"
    assert result["citation_keys"] == ["Chen2026MetadataGrounding"]
    assert result["paper_retrieval_evidence"]["source_level"] == "USER_NOTE_LEAD"


def test_obsidian_fixture_does_not_claim_verified_source():
    result = load_obsidian_note_fixture(FIXTURES / "obsidian_note_sample.md")

    serialized = json.dumps(result, ensure_ascii=False)
    assert "VERIFIED_SOURCE" not in serialized
    assert "real Obsidian vault access requires explicit authorization" in serialized


def test_obsidian_excerpt_redacts_sensitive_tokens(tmp_path):
    note = tmp_path / "synthetic_note.md"
    note.write_text(
        "---\nnote_id: test-note\ntitle: Test\n---\nparagraph_text: SECRET writelab_token: TOKEN",
        encoding="utf-8",
    )

    result = load_obsidian_note_fixture(note)

    assert "SECRET" not in result["redacted_excerpt"]
    assert "TOKEN" not in result["redacted_excerpt"]
