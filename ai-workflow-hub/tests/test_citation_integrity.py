"""Citation Integrity Gate tests for offline paper MVP."""

from ai_workflow_hub.context_layer.adapters.citation_integrity import (
    GENERAL_MODEL_SUGGESTION,
    SOURCE_NOT_AVAILABLE,
    USER_NOTE_LEAD,
    VERIFIED_SOURCE,
    classify_citation_evidence,
)


def test_verified_zotero_metadata_is_verified_source():
    result = classify_citation_evidence(
        zotero_metadata={
            "citation_key": "Chen2026MetadataGrounding",
            "title": "Synthetic title",
            "year": 2026,
            "doi": "10.0000/synthetic.metadata.2026",
        }
    )

    assert result["source_level"] == VERIFIED_SOURCE
    assert result["source_available"] is True
    assert result["blocked"] is False


def test_obsidian_note_only_is_user_note_lead():
    result = classify_citation_evidence(
        obsidian_note={"citation_key": "Chen2026MetadataGrounding"}
    )

    assert result["source_level"] == USER_NOTE_LEAD
    assert result["source_available"] is True
    assert result["blocked"] is False


def test_model_suggestion_only_is_not_citation_evidence():
    result = classify_citation_evidence(model_suggestion="Maybe cite Doe 2020.")

    assert result["source_level"] == GENERAL_MODEL_SUGGESTION
    assert result["source_available"] is False
    assert result["blocked"] is False


def test_missing_source_returns_source_not_available():
    result = classify_citation_evidence()

    assert result["source_level"] == SOURCE_NOT_AVAILABLE
    assert result["source_available"] is False
    assert result["blocked"] is True


def test_fake_doi_year_title_without_source_is_blocked():
    result = classify_citation_evidence(
        citation_claim={
            "title": "Fabricated Workflow Study",
            "year": 2099,
            "doi": "10.9999/fake.doi",
        }
    )

    assert result["source_level"] == SOURCE_NOT_AVAILABLE
    assert result["blocked"] is True
    assert set(result["fabricated_fields"]) == {"title", "year", "doi"}


def test_forbidden_private_fields_are_rejected():
    result = classify_citation_evidence(
        zotero_metadata={
            "citation_key": "Unsafe",
            "pdf_full_text": "private full text must not enter evidence",
        }
    )

    assert result["blocked"] is True
    assert result["reason"] == "forbidden_private_source_field_present"
