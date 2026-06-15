"""Zotero metadata-only real pilot adapter.

This adapter only reads a user-provided metadata export file. It never discovers
Zotero storage, attachments, PDFs, full text caches, notes, browser/CDP, cloud,
or API credentials.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .citation_integrity import VERIFIED_SOURCE
from .paper_real_pilot_gate import validate_runtime_authorization

PASS_METADATA_ONLY = "PASS_METADATA_ONLY"
CONNECTION_REQUIRED = "ZOTERO_METADATA_CONNECTION_REQUIRED"
BLOCKED = "BLOCKED"

ALLOWED_EXPORT_MODES = {"export_file"}
ALLOWED_METADATA_FIELDS = {
    "item_key",
    "item_type",
    "title",
    "creators",
    "year",
    "date",
    "publication_title",
    "publisher",
    "doi",
    "isbn",
    "url",
    "tags",
    "collections",
    "citation_key",
}
FORBIDDEN_EXPORT_FIELDS = {
    "abstract",
    "attachment",
    "attachments",
    "attachments_raw",
    "file",
    "files",
    "full_text",
    "local_file_path_to_private_pdf",
    "matched_text",
    "notes",
    "paragraph_text",
    "pdf",
    "pdf_full_text",
    "pdf_text",
    "private_notes_raw",
    "text_span",
    "user_annotations_raw",
    "writelab_token",
    "zotero_attachment_path",
}


def _utc_now_text() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fingerprint(value: Any) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _iter_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        keys = set(value)
        for child in value.values():
            keys.update(_iter_keys(child))
        return keys
    if isinstance(value, list):
        keys: set[str] = set()
        for child in value:
            keys.update(_iter_keys(child))
        return keys
    return set()


def _as_items(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        candidates = raw
    elif isinstance(raw, dict) and isinstance(raw.get("items"), list):
        candidates = raw["items"]
    elif isinstance(raw, dict) and isinstance(raw.get("data"), list):
        candidates = raw["data"]
    elif isinstance(raw, dict):
        candidates = [raw]
    else:
        return []

    items: list[dict[str, Any]] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        data = candidate.get("data") if isinstance(candidate.get("data"), dict) else candidate
        items.append(data)
    return items


def _creator_names(creators: Any) -> list[str]:
    if not isinstance(creators, list):
        return []
    names: list[str] = []
    for creator in creators:
        if isinstance(creator, str):
            names.append(creator)
        elif isinstance(creator, dict):
            full = " ".join(
                part
                for part in (
                    str(creator.get("firstName", "")).strip(),
                    str(creator.get("lastName", "")).strip(),
                )
                if part
            )
            if full:
                names.append(full)
            elif creator.get("name"):
                names.append(str(creator["name"]))
    return names


def _normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    date_text = str(item.get("date", "") or "")
    year = item.get("year")
    if year is None and date_text[:4].isdigit():
        year = int(date_text[:4])
    normalized = {
        "item_key": item.get("item_key") or item.get("key") or item.get("itemKey"),
        "item_type": item.get("item_type") or item.get("itemType") or item.get("type"),
        "title": item.get("title"),
        "creators": _creator_names(item.get("creators") or item.get("authors")),
        "year": year,
        "date": item.get("date"),
        "publication_title": item.get("publicationTitle") or item.get("publication_title"),
        "publisher": item.get("publisher"),
        "doi": item.get("DOI") or item.get("doi"),
        "isbn": item.get("ISBN") or item.get("isbn"),
        "url": item.get("url") or item.get("URL"),
        "tags": item.get("tags"),
        "collections": item.get("collections"),
        "citation_key": item.get("citation_key") or item.get("citekey") or item.get("citationKey"),
    }
    return {key: value for key, value in normalized.items() if key in ALLOWED_METADATA_FIELDS and value}


def _connection_required(reason: str) -> dict[str, Any]:
    return {
        "pilot_status": CONNECTION_REQUIRED,
        "source_available": False,
        "human_required": True,
        "reasons": [reason],
    }


def build_real_zotero_metadata_pilot_report(
    *,
    authorization_decision_path: str | Path | None,
    source_mode: str | None,
    export_path: str | Path | None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a metadata-only pilot report from an approved export file."""
    generated = generated_at or _utc_now_text()
    base = {
        "profile": "paper_real_zotero_metadata_only_pilot_report",
        "schema_version": "1.0",
        "task_id": "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
        "project_id": "dev-frame-opencode",
        "workflow_type": "paper",
        "generated_at": generated,
        "connection": {
            "authorization_decision_path_present": bool(authorization_decision_path),
            "source_mode": source_mode or "",
            "export_path_present": bool(export_path),
            "uses_api_key": False,
            "uses_browser_cdp": False,
            "uses_cloud": False,
        },
        "privacy_boundary": {
            "zotero_attachments_read": False,
            "pdf_read": False,
            "full_text_read": False,
            "obsidian_read": False,
            "private_rag_used": False,
            "live_writelab_called": False,
            "raw_sensitive_fields_absent": True,
        },
        "final_acceptance_claimed": False,
    }

    if not authorization_decision_path:
        return {**base, **_connection_required("missing_authorization_decision_path")}
    decision_path = Path(authorization_decision_path)
    if not decision_path.exists():
        return {**base, **_connection_required("authorization_decision_path_not_found")}

    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    authorization = decision.get("runtime_authorization")
    auth_result = validate_runtime_authorization(
        authorization if isinstance(authorization, dict) else None,
        task_id="PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
        project_id="dev-frame-opencode",
        operation="real_zotero_metadata",
        source="zotero_metadata",
        repo_path="ai-workflow-hub/docs/paper/PAPER_REAL_PILOT_PREAUTH_PACKET.md",
    )
    if not auth_result["allowed"]:
        return {
            **base,
            "pilot_status": BLOCKED,
            "source_available": False,
            "human_required": True,
            "authorization_result": auth_result,
            "reasons": [f"authorization:{reason}" for reason in auth_result["reasons"]],
        }

    if source_mode not in ALLOWED_EXPORT_MODES:
        return {**base, **_connection_required("missing_or_unsupported_source_mode")}
    if not export_path:
        return {**base, **_connection_required("missing_zotero_metadata_export_path")}
    export = Path(export_path)
    if not export.exists():
        return {**base, **_connection_required("zotero_metadata_export_path_not_found")}

    raw = json.loads(export.read_text(encoding="utf-8-sig"))
    forbidden = sorted(FORBIDDEN_EXPORT_FIELDS.intersection(_iter_keys(raw)))
    if forbidden:
        return {
            **base,
            "pilot_status": BLOCKED,
            "source_available": False,
            "human_required": True,
            "authorization_result": auth_result,
            "reasons": ["forbidden_metadata_export_fields_present"],
            "forbidden_fields": forbidden,
        }

    records = [_normalize_item(item) for item in _as_items(raw)]
    records = [record for record in records if record]
    fingerprints = [_fingerprint(record) for record in records]
    redacted_samples = [
        {
            "item_fingerprint": fingerprint,
            "item_type": record.get("item_type", ""),
            "year": record.get("year", ""),
            "has_doi": bool(record.get("doi")),
            "has_url": bool(record.get("url")),
        }
        for record, fingerprint in zip(records[:3], fingerprints[:3], strict=False)
    ]
    return {
        **base,
        "pilot_status": PASS_METADATA_ONLY,
        "source_available": True,
        "human_required": False,
        "authorization_result": auth_result,
        "metadata_summary": {
            "item_count": len(records),
            "allowed_fields": sorted(ALLOWED_METADATA_FIELDS),
            "metadata_fingerprints": fingerprints,
            "redacted_samples": redacted_samples,
        },
        "evidence_manifest": {
            "manifest_id": "paper-real-zotero-metadata-only-pilot-evidence-a1",
            "task_id": "PAPER_REAL_ZOTERO_METADATA_ONLY_PILOT_A1",
            "runtime_authorization_ref": auth_result["authorization_id"],
            "source_records": [
                {
                    "source_id": fingerprint,
                    "source_type": "zotero_metadata",
                    "source_level": VERIFIED_SOURCE,
                    "privacy_level": "metadata_only",
                    "path_or_citation_key": fingerprint,
                    "retrieved_at": generated,
                    "stale_status": "unknown",
                    "hash_or_metadata_fingerprint": fingerprint,
                }
                for fingerprint in fingerprints
            ],
            "retrieval_records": redacted_samples,
            "redaction_records": [
                {"field": "zotero_attachment_path", "action": "blocked", "status": "pass"},
                {"field": "pdf_text", "action": "blocked", "status": "pass"},
                {"field": "full_text", "action": "blocked", "status": "pass"},
                {"field": "paragraph_text", "action": "blocked", "status": "pass"},
                {"field": "writelab_token", "action": "blocked", "status": "pass"},
            ],
            "commands_run": ["aihub paper real-zotero-metadata-pilot"],
            "tests_run": ["tests/test_paper_real_zotero_metadata_only_pilot.py"],
            "artifacts_generated": ["paper-real-zotero-metadata-only-pilot.json"],
            "raw_sensitive_fields_absent": True,
            "contains_real_private_content": False,
            "contains_live_writelab_payload": False,
            "reviewer_required": True,
        },
    }
