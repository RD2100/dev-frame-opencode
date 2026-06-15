"""Synthetic Obsidian markdown note adapter candidate.

This adapter reads only explicit markdown fixture paths. It does not scan a
real vault and notes are classified as USER_NOTE_LEAD, never VERIFIED_SOURCE.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

try:
    import yaml
except Exception:  # pragma: no cover - yaml is already a project dependency.
    yaml = None

from .citation_integrity import USER_NOTE_LEAD


def _split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    _, frontmatter, body = text.split("---", 2)
    if yaml is None:
        return {}, body
    parsed = yaml.safe_load(frontmatter) or {}
    if not isinstance(parsed, dict):
        return {}, body
    return parsed, body


def _redact_excerpt(text: str, limit: int = 180) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    compact = re.sub(
        r"(paragraph_text|writelab_token)\s*:\s*\S+",
        "[REDACTED]",
        compact,
    )
    return compact[:limit]


def load_obsidian_note_fixture(path: str | Path) -> dict[str, Any]:
    """Load a synthetic markdown note fixture as a citation lead."""
    note_path = Path(path)
    text = note_path.read_text(encoding="utf-8")
    frontmatter, body = _split_frontmatter(text)
    citation_keys = sorted(set(re.findall(r"@([A-Za-z0-9:_-]+)", text)))
    links = sorted(set(re.findall(r"\[\[([^\]]+)\]\]", text)))

    return {
        "obsidian_status": "FIXTURE_ONLY",
        "source_level": USER_NOTE_LEAD,
        "note_title": frontmatter.get("title") or note_path.stem,
        "note_path": str(note_path),
        "frontmatter": frontmatter,
        "outbound_links": links,
        "citation_keys": citation_keys,
        "redacted_excerpt": _redact_excerpt(body),
        "paper_retrieval_evidence": {
            "source_id": frontmatter.get("note_id", note_path.stem),
            "source_type": "obsidian_note_fixture",
            "citation_key": citation_keys[0] if citation_keys else None,
            "note_path": str(note_path),
            "file_path": None,
            "snippet": _redact_excerpt(body),
            "retrieval_score": 0.75,
            "retrieved_at": frontmatter.get("updated_at"),
            "stale_status": "fresh",
            "source_level": USER_NOTE_LEAD,
            "privacy_level": "synthetic_note",
        },
        "human_required": False,
        "known_gaps": ["real Obsidian vault access requires explicit authorization"],
    }
