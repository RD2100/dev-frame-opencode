"""RAG retrieval evidence contract helpers for offline paper MVP validation."""

from __future__ import annotations

from typing import Any

from .citation_integrity import SOURCE_NOT_AVAILABLE


def build_retrieval_evidence(
    *,
    source_id: str | None,
    source_type: str,
    source_level: str,
    privacy_level: str,
    snippet: str = "",
    citation_key: str | None = None,
    note_path: str | None = None,
    file_path: str | None = None,
    retrieval_score: float | None = None,
    retrieved_at: str | None = None,
    stale_status: str = "fresh",
) -> dict[str, Any]:
    """Build retrieval evidence without pretending model memory is a source."""
    if not source_id:
        return {
            "source_id": "",
            "source_type": source_type,
            "citation_key": citation_key,
            "note_path": note_path,
            "file_path": file_path,
            "snippet": "",
            "retrieval_score": None,
            "retrieved_at": retrieved_at,
            "stale_status": "unknown",
            "source_level": SOURCE_NOT_AVAILABLE,
            "privacy_level": privacy_level,
            "source_available": False,
            "human_required": True,
        }

    return {
        "source_id": source_id,
        "source_type": source_type,
        "citation_key": citation_key,
        "note_path": note_path,
        "file_path": file_path,
        "snippet": snippet,
        "retrieval_score": retrieval_score,
        "retrieved_at": retrieved_at,
        "stale_status": stale_status,
        "source_level": source_level,
        "privacy_level": privacy_level,
        "source_available": True,
        "human_required": privacy_level == "private_blocked",
    }


def mark_retrieval_stale(evidence: dict[str, Any], stale_status: str) -> dict[str, Any]:
    """Return a copy of evidence with explicit stale/deleted status."""
    updated = dict(evidence)
    updated["stale_status"] = stale_status
    return updated
