"""Paper RAG retrieval evidence contract tests."""

from ai_workflow_hub.context_layer.adapters.paper_rag_evidence import (
    build_retrieval_evidence,
    mark_retrieval_stale,
)


def test_build_verified_metadata_retrieval_evidence():
    evidence = build_retrieval_evidence(
        source_id="zotero-fixture:Chen2026MetadataGrounding",
        source_type="zotero_metadata_fixture",
        citation_key="Chen2026MetadataGrounding",
        source_level="VERIFIED_SOURCE",
        privacy_level="public_metadata",
        snippet="Synthetic metadata abstract.",
        retrieval_score=1.0,
        retrieved_at="2026-06-15T00:00:00Z",
    )

    assert evidence["source_available"] is True
    assert evidence["source_level"] == "VERIFIED_SOURCE"
    assert evidence["stale_status"] == "fresh"


def test_missing_source_is_source_not_available():
    evidence = build_retrieval_evidence(
        source_id=None,
        source_type="model_memory",
        source_level="GENERAL_MODEL_SUGGESTION",
        privacy_level="public_metadata",
    )

    assert evidence["source_available"] is False
    assert evidence["source_level"] == "SOURCE_NOT_AVAILABLE"
    assert evidence["human_required"] is True


def test_stale_source_is_explicitly_marked():
    evidence = build_retrieval_evidence(
        source_id="obsidian-fixture:note",
        source_type="obsidian_note_fixture",
        source_level="USER_NOTE_LEAD",
        privacy_level="synthetic_note",
    )

    stale = mark_retrieval_stale(evidence, "stale")

    assert stale["stale_status"] == "stale"
    assert evidence["stale_status"] == "fresh"
