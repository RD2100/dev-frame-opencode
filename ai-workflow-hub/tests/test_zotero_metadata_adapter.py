"""Zotero metadata-only adapter candidate tests."""

import json
from pathlib import Path

from ai_workflow_hub.context_layer.adapters.zotero_metadata_adapter import (
    load_zotero_metadata_fixture,
)

FIXTURES = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "ai_workflow_hub"
    / "domains"
    / "paper"
    / "fixtures"
)


def test_zotero_fixture_is_metadata_only_verified_source():
    result = load_zotero_metadata_fixture(FIXTURES / "zotero_metadata_sample.json")

    assert result["zotero_status"] == "FIXTURE_ONLY"
    assert result["source_level"] == "VERIFIED_SOURCE"
    assert result["source_available"] is True
    assert result["paper_retrieval_evidence"]["privacy_level"] == "public_metadata"
    assert "pdf_full_text" not in json.dumps(result, ensure_ascii=False)


def test_missing_zotero_fixture_does_not_probe_real_library(tmp_path):
    result = load_zotero_metadata_fixture(tmp_path / "missing.json")

    assert result["zotero_status"] == "SOURCE_NOT_AVAILABLE"
    assert result["source_level"] == "SOURCE_NOT_AVAILABLE"
    assert result["human_required"] is True


def test_forbidden_zotero_full_text_field_is_rejected(tmp_path):
    fixture = tmp_path / "unsafe_zotero.json"
    fixture.write_text(
        json.dumps({
            "citation_key": "Unsafe",
            "title": "Unsafe",
            "pdf_full_text": "private full text",
        }),
        encoding="utf-8",
    )

    result = load_zotero_metadata_fixture(fixture)

    assert result["zotero_status"] == "REJECTED_FORBIDDEN_FIELDS"
    assert result["source_available"] is False
    assert result["forbidden_fields"] == ["pdf_full_text"]
