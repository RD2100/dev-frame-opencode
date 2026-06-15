from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from ai_workflow_hub.context_layer.adapters.paper_real_pilot_gate import (
    HUMAN_REQUIRED,
    PASS,
    validate_evidence_manifest,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_SCHEMA = PROJECT_ROOT / "schemas" / "paper_evidence_manifest.schema.json"


def valid_evidence_manifest(**overrides):
    manifest = {
        "manifest_id": "manifest-a1",
        "task_id": "REAL_PILOT_AUTHORIZATION_GATE_A1",
        "runtime_authorization_ref": "auth-real-pilot-a1",
        "source_records": [
            {
                "source_id": "zotero:item:ABC123",
                "source_type": "zotero_metadata",
                "source_level": "VERIFIED_SOURCE",
                "privacy_level": "metadata_only",
                "path_or_citation_key": "doe2026metadata",
                "retrieved_at": "2026-06-15T00:00:00+00:00",
                "stale_status": "fresh",
                "hash_or_metadata_fingerprint": "sha256:metadata",
            }
        ],
        "retrieval_records": [
            {"retrieval_id": "ret-a1", "source_id": "zotero:item:ABC123"}
        ],
        "redaction_records": [
            {"field": "paragraph_text", "action": "blocked", "status": "pass"},
            {"field": "writelab_token", "action": "blocked", "status": "pass"},
        ],
        "commands_run": ["python -m pytest tests/test_paper_evidence_manifest.py -q"],
        "tests_run": ["tests/test_paper_evidence_manifest.py"],
        "artifacts_generated": ["manifest-a1.json"],
        "raw_sensitive_fields_absent": True,
        "contains_real_private_content": False,
        "contains_live_writelab_payload": False,
        "reviewer_required": True,
    }
    manifest.update(overrides)
    return manifest


def test_evidence_manifest_schema_accepts_safe_manifest():
    schema = json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))
    manifest = valid_evidence_manifest()

    jsonschema.validate(instance=manifest, schema=schema)
    result = validate_evidence_manifest(manifest)

    assert result["status"] == PASS
    assert result["allowed"] is True


def test_evidence_manifest_fails_closed_on_raw_sensitive_fields():
    manifest = valid_evidence_manifest(raw_sensitive_fields_absent=False)

    result = validate_evidence_manifest(manifest)

    assert result["status"] == HUMAN_REQUIRED
    assert result["allowed"] is False
    assert "raw_sensitive_fields_present" in result["reasons"]


def test_evidence_manifest_fails_closed_on_live_writelab_payload():
    manifest = valid_evidence_manifest(contains_live_writelab_payload=True)

    result = validate_evidence_manifest(manifest)

    assert result["allowed"] is False
    assert "contains_live_writelab_payload" in result["reasons"]


def test_evidence_manifest_rejects_obsidian_note_as_verified_source():
    manifest = valid_evidence_manifest(
        source_records=[
            {
                "source_id": "obsidian:note:lit-context",
                "source_type": "obsidian_note",
                "source_level": "VERIFIED_SOURCE",
                "privacy_level": "private_allowlisted",
                "path_or_citation_key": "lit/context.md",
                "retrieved_at": "2026-06-15T00:00:00+00:00",
                "stale_status": "fresh",
                "hash_or_metadata_fingerprint": "sha256:note",
            }
        ]
    )

    result = validate_evidence_manifest(manifest)

    assert result["allowed"] is False
    assert "source_records[0]_obsidian_note_cannot_be_verified_source" in result["reasons"]
