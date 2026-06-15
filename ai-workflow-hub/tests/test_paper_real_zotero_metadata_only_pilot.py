from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
import pytest
from typer.testing import CliRunner

from ai_workflow_hub.cli import app
from ai_workflow_hub.context_layer.adapters.paper_real_pilot_authorization_request import (
    build_human_runtime_authorization_decision,
)
from ai_workflow_hub.context_layer.adapters.zotero_metadata_real_pilot import (
    build_real_zotero_metadata_pilot_report,
)


runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_SCHEMA = PROJECT_ROOT / "schemas" / "paper_real_zotero_metadata_only_pilot_report.schema.json"


def load_schema() -> dict:
    return json.loads(REPORT_SCHEMA.read_text(encoding="utf-8"))


def write_decision(path: Path) -> None:
    path.write_text(
        json.dumps(
            build_human_runtime_authorization_decision(
                generated_at="2026-06-15T00:00:00+00:00",
            ),
            indent=2,
        ),
        encoding="utf-8",
    )


def write_export(path: Path) -> None:
    path.write_text(
        json.dumps(
            [
                {
                    "key": "ABCD1234",
                    "itemType": "journalArticle",
                    "title": "Real Metadata Only Export",
                    "creators": [{"firstName": "Ada", "lastName": "Lovelace"}],
                    "date": "2026-01-01",
                    "publicationTitle": "Metadata Journal",
                    "DOI": "10.0000/metadata-only",
                    "tags": [{"tag": "metadata-only"}],
                }
            ]
        ),
        encoding="utf-8",
    )


def test_missing_connection_returns_connection_required():
    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=None,
        source_mode=None,
        export_path=None,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["source_available"] is False
    assert report["human_required"] is True
    assert "missing_authorization_decision_path" in report["reasons"]


def test_export_file_metadata_only_pilot_passes_with_authorization(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.json"
    write_decision(decision_path)
    write_export(export_path)

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "zotero_api_json"
    assert report["scope_limits"]["export_size_within_limit"] is True
    assert report["scope_limits"]["item_count"] == 1
    assert report["scope_limits"]["item_count_within_limit"] is True
    assert report["source_available"] is True
    assert report["human_required"] is False
    assert report["metadata_summary"]["item_count"] == 1
    assert report["metadata_summary"]["metadata_fingerprints"][0].startswith("sha256:")
    assert "Real Metadata Only Export" not in json.dumps(
        report["metadata_summary"]["redacted_samples"],
        ensure_ascii=False,
    )
    assert report["privacy_boundary"]["pdf_read"] is False
    assert report["evidence_manifest"]["metadata_format_detected"] == "zotero_api_json"
    assert report["evidence_manifest"]["scope_limits"] == report["scope_limits"]
    assert report["evidence_manifest"]["raw_sensitive_fields_absent"] is True
    assert report["evidence_manifest"]["final_acceptance_claimed"] is False


def test_pass_report_schema_requires_manifest_boundary_fields(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.json"
    write_decision(decision_path)
    write_export(export_path)

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    schema = load_schema()
    missing_format = json.loads(json.dumps(report))
    del missing_format["evidence_manifest"]["metadata_format_detected"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=missing_format, schema=schema)

    missing_scope = json.loads(json.dumps(report))
    del missing_scope["evidence_manifest"]["scope_limits"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=missing_scope, schema=schema)

    final_acceptance_claimed = json.loads(json.dumps(report))
    final_acceptance_claimed["evidence_manifest"]["final_acceptance_claimed"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=final_acceptance_claimed, schema=schema)

    raw_top_level_extra = json.loads(json.dumps(report))
    raw_top_level_extra["paragraph_text"] = (
        "Raw paragraph text must not be accepted as top-level report evidence"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_top_level_extra, schema=schema)

    raw_summary_sample = json.loads(json.dumps(report))
    raw_summary_sample["metadata_summary"]["redacted_samples"][0]["title"] = (
        "Raw metadata title must not be accepted in summary sample evidence"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_summary_sample, schema=schema)

    raw_authorization_payload = json.loads(json.dumps(report))
    raw_authorization_payload["authorization_result"]["runtime_authorization"] = {
        "paragraph_text": "Raw authorization payload must not be accepted in reports"
    }
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_authorization_payload, schema=schema)


def test_pass_report_schema_requires_structured_manifest_records(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.json"
    write_decision(decision_path)
    write_export(export_path)

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    schema = load_schema()
    jsonschema.validate(instance=report, schema=schema)

    attachment_source = json.loads(json.dumps(report))
    attachment_source["evidence_manifest"]["source_records"][0]["source_type"] = "zotero_attachment"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=attachment_source, schema=schema)

    raw_retrieval = json.loads(json.dumps(report))
    raw_retrieval["evidence_manifest"]["retrieval_records"][0]["title"] = (
        "Raw metadata title must not be in retrieval evidence"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_retrieval, schema=schema)

    weak_redaction = json.loads(json.dumps(report))
    weak_redaction["evidence_manifest"]["redaction_records"][0]["status"] = "unchecked"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=weak_redaction, schema=schema)

    missing_commands = json.loads(json.dumps(report))
    del missing_commands["evidence_manifest"]["commands_run"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=missing_commands, schema=schema)

    raw_manifest_extra = json.loads(json.dumps(report))
    raw_manifest_extra["evidence_manifest"]["paragraph_text"] = (
        "Raw paragraph text must not be accepted as extra manifest evidence"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_manifest_extra, schema=schema)

    raw_source_extra = json.loads(json.dumps(report))
    raw_source_extra["evidence_manifest"]["source_records"][0]["zotero_attachment_path"] = (
        "storage/ABCD1234/private.pdf"
    )
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=raw_source_extra, schema=schema)


def test_export_file_with_utf8_bom_is_supported(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export-bom.json"
    write_decision(decision_path)
    write_export(export_path)
    text = export_path.read_text(encoding="utf-8")
    export_path.write_text(text, encoding="utf-8-sig")

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "zotero_api_json"
    assert report["metadata_summary"]["item_count"] == 1


def test_better_bibtex_json_export_is_supported_without_raw_metadata_dump(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "better-bibtex-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps(
            [
                {
                    "citationKey": "Lovelace2026Metadata",
                    "itemType": "journalArticle",
                    "title": "Better BibTeX Metadata Only",
                    "creators": [{"firstName": "Ada", "lastName": "Lovelace"}],
                    "date": "2026",
                    "DOI": "10.0000/bbt",
                }
            ]
        ),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "better_bibtex_json"
    assert report["metadata_summary"]["item_count"] == 1
    assert "Better BibTeX Metadata Only" not in json.dumps(report, ensure_ascii=False)


def test_csl_json_export_is_supported_without_raw_metadata_dump(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "csl-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps(
            [
                {
                    "id": "doe2026",
                    "type": "article-journal",
                    "title": "CSL Metadata Only",
                    "author": [{"given": "Ada", "family": "Lovelace"}],
                    "issued": {"date-parts": [[2026]]},
                    "container-title": "CSL Journal",
                    "DOI": "10.0000/csl",
                }
            ]
        ),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "csl_json"
    assert report["metadata_summary"]["item_count"] == 1
    assert "CSL Metadata Only" not in json.dumps(report, ensure_ascii=False)


def test_zotero_api_json_items_export_is_supported(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-api-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "data": {
                            "key": "WXYZ9876",
                            "itemType": "book",
                            "title": "Nested API Metadata Only",
                            "creators": [{"name": "Metadata Author"}],
                            "date": "2026",
                        }
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "zotero_api_json"
    assert report["metadata_summary"]["item_count"] == 1
    assert "Nested API Metadata Only" not in json.dumps(report, ensure_ascii=False)


def test_bibtex_export_is_supported_without_raw_metadata_dump(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.bib"
    write_decision(decision_path)
    export_path.write_text(
        """
        @article{doe2026,
          title={BibTeX Metadata Export},
          author={Ada Lovelace and Grace Hopper},
          year={2026},
          journal={Metadata Journal},
          doi={10.0000/bibtex},
          url={https://example.test/bibtex},
          keywords={metadata-only, pilot}
        }
        """,
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "bibtex"
    assert report["metadata_summary"]["item_count"] == 1
    assert "BibTeX Metadata Export" not in json.dumps(report, ensure_ascii=False)


def test_bibtex_export_with_forbidden_fields_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "unsafe-zotero-export.bib"
    write_decision(decision_path)
    export_path.write_text(
        """
        @article{unsafe2026,
          title={Unsafe BibTeX Metadata Export},
          file={C:/Users/RD/Zotero/storage/PRIVATE/file.pdf},
          abstract={Private abstract text},
          note={Private note text}
        }
        """,
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["connection"]["metadata_format_detected"] == "bibtex"
    assert {"abstract", "file", "note"}.issubset(set(report["forbidden_fields"]))


def test_malformed_bibtex_export_is_connection_required(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "malformed-zotero-export.bib"
    write_decision(decision_path)
    export_path.write_text(
        "@article{broken,title={Malformed BibTeX Metadata Export}",
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["connection"]["metadata_format_detected"] == "bibtex"
    assert report["reasons"] == ["malformed_or_empty_bibtex_export"]


def test_ris_export_is_supported_without_raw_metadata_dump(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.ris"
    write_decision(decision_path)
    export_path.write_text(
        """
TY  - JOUR
ID  - doe2026
TI  - RIS Metadata Export
AU  - Ada Lovelace
AU  - Grace Hopper
PY  - 2026
JO  - Metadata Journal
DO  - 10.0000/ris
UR  - https://example.test/ris
KW  - metadata-only
KW  - pilot
ER  -
        """,
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "PASS_METADATA_ONLY"
    assert report["connection"]["metadata_format_detected"] == "ris"
    assert report["metadata_summary"]["item_count"] == 1
    assert "RIS Metadata Export" not in json.dumps(report, ensure_ascii=False)


def test_ris_export_with_forbidden_fields_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "unsafe-zotero-export.ris"
    write_decision(decision_path)
    export_path.write_text(
        """
TY  - JOUR
ID  - unsafe2026
TI  - Unsafe RIS Export
AB  - Private abstract text
N1  - Private note text
L1  - C:/Users/RD/Zotero/storage/PRIVATE/file.pdf
ER  -
        """,
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["connection"]["metadata_format_detected"] == "ris"
    assert {"abstract", "attachmentPath", "note"}.issubset(
        set(report["forbidden_fields"])
    )


def test_malformed_ris_export_is_connection_required(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "malformed-zotero-export.ris"
    write_decision(decision_path)
    export_path.write_text(
        """
TY  - JOUR
TI  - Missing End Record
        """,
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["connection"]["metadata_format_detected"] == "ris"
    assert report["reasons"] == ["malformed_or_empty_ris_export"]


def test_rdf_export_is_detected_but_not_parsed_without_parser_support(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.rdf"
    write_decision(decision_path)
    export_path.write_text(
        '<?xml version="1.0"?><rdf:RDF></rdf:RDF>',
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["connection"]["metadata_format_detected"] == "rdf"
    assert report["reasons"] == ["unsupported_metadata_format:rdf"]


def test_export_with_forbidden_fields_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "unsafe-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps([{"key": "BAD", "title": "Unsafe", "pdf_text": "private"}]),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert "pdf_text" in report["forbidden_fields"]
    assert report["privacy_boundary"]["raw_sensitive_fields_absent"] is True


def test_export_with_zotero_storage_or_note_fields_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "unsafe-storage-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps(
            [
                {
                    "key": "BAD2",
                    "itemType": "journalArticle",
                    "title": "Unsafe Storage",
                    "localLibraryPath": "C:/Users/RD/Zotero/storage/PRIVATE/file.pdf",
                    "abstractNote": "Private abstract text",
                    "itemURI": "zotero://select/items/PRIVATE",
                    "attachmentpath": "C:/Users/RD/Zotero/storage/PRIVATE/other.pdf",
                }
            ]
        ),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["connection"]["metadata_format_detected"] == "zotero_api_json"
    assert {"abstractNote", "attachmentpath", "itemURI", "localLibraryPath"}.issubset(
        set(report["forbidden_fields"])
    )


def test_export_file_size_limit_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "oversized-export.json"
    write_decision(decision_path)
    write_export(export_path)

    with patch(
        "ai_workflow_hub.context_layer.adapters.zotero_metadata_real_pilot.MAX_EXPORT_BYTES",
        10,
    ):
        report = build_real_zotero_metadata_pilot_report(
            authorization_decision_path=decision_path,
            source_mode="export_file",
            export_path=export_path,
            generated_at="2026-06-15T00:00:00+00:00",
        )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["human_required"] is True
    assert report["reasons"] == ["metadata_export_size_limit_exceeded"]
    assert report["scope_limits"]["max_export_bytes"] == 10
    assert report["scope_limits"]["export_size_within_limit"] is False


def test_export_item_count_limit_is_blocked(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "too-many-items-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps(
            [
                {"key": "ITEM1", "itemType": "journalArticle", "title": "One"},
                {"key": "ITEM2", "itemType": "journalArticle", "title": "Two"},
            ]
        ),
        encoding="utf-8",
    )

    with patch(
        "ai_workflow_hub.context_layer.adapters.zotero_metadata_real_pilot.MAX_EXPORT_ITEMS",
        1,
    ):
        report = build_real_zotero_metadata_pilot_report(
            authorization_decision_path=decision_path,
            source_mode="export_file",
            export_path=export_path,
            generated_at="2026-06-15T00:00:00+00:00",
        )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["human_required"] is True
    assert report["reasons"] == ["metadata_export_item_count_limit_exceeded"]
    assert report["connection"]["metadata_format_detected"] == "zotero_api_json"
    assert report["scope_limits"]["max_items"] == 1
    assert report["scope_limits"]["item_count"] == 2
    assert report["scope_limits"]["item_count_within_limit"] is False


def test_unrecognized_json_metadata_export_is_connection_required(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "unrecognized-export.json"
    write_decision(decision_path)
    export_path.write_text(
        json.dumps([{"unexpected": "value"}]),
        encoding="utf-8",
    )

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["human_required"] is True
    assert report["reasons"] == ["empty_or_unrecognized_metadata_export"]
    assert report["scope_limits"]["item_count"] == 1


def test_empty_json_metadata_object_is_connection_required(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "empty-object-export.json"
    write_decision(decision_path)
    export_path.write_text(json.dumps({}), encoding="utf-8")

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["human_required"] is True
    assert report["reasons"] == ["empty_or_unrecognized_metadata_export"]


def test_pdf_export_file_type_is_blocked_before_reading(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "not-metadata.pdf"
    write_decision(decision_path)
    export_path.write_bytes(b"%PDF-1.7 private attachment bytes")

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["human_required"] is True
    assert report["reasons"] == ["non_metadata_export_file_type"]
    assert report["forbidden_file_suffix"] == ".pdf"


def test_zotero_database_export_file_type_is_blocked_before_reading(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero.sqlite"
    write_decision(decision_path)
    export_path.write_bytes(b"SQLite format 3\x00private zotero database bytes")

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "BLOCKED"
    assert report["human_required"] is True
    assert report["reasons"] == ["non_metadata_export_file_type"]
    assert report["forbidden_file_suffix"] == ".sqlite"


def test_non_utf8_metadata_export_is_connection_required_not_crash(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "non-utf8-export.ris"
    write_decision(decision_path)
    export_path.write_bytes(b"\xff\xfe\x00\x00")

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="export_file",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert report["human_required"] is True
    assert report["reasons"] == ["unsupported_or_non_utf8_metadata_export"]


def test_web_api_mode_is_not_authorized(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.json"
    write_decision(decision_path)
    write_export(export_path)

    report = build_real_zotero_metadata_pilot_report(
        authorization_decision_path=decision_path,
        source_mode="web_api",
        export_path=export_path,
        generated_at="2026-06-15T00:00:00+00:00",
    )

    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"
    assert "missing_or_unsupported_source_mode" in report["reasons"]
    assert report["connection"]["uses_cloud"] is False


def test_pilot_cli_reports_connection_required_without_env():
    with patch.dict("os.environ", {}, clear=True), patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            ["paper", "real-zotero-metadata-pilot"],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    report = json.loads(result.output)
    jsonschema.validate(instance=report, schema=load_schema())
    assert report["pilot_status"] == "ZOTERO_METADATA_CONNECTION_REQUIRED"


def test_pilot_cli_can_read_authorized_export_file(tmp_path):
    decision_path = tmp_path / "decision.json"
    export_path = tmp_path / "zotero-export.json"
    output_path = tmp_path / "pilot-report.json"
    write_decision(decision_path)
    write_export(export_path)

    with patch("ai_workflow_hub.cli.init_env"):
        result = runner.invoke(
            app,
            [
                "paper",
                "real-zotero-metadata-pilot",
                "--authorization-decision",
                str(decision_path),
                "--source-mode",
                "export_file",
                "--export-path",
                str(export_path),
                "--output",
                str(output_path),
            ],
            catch_exceptions=False,
        )

    assert result.exit_code == 0
    stdout_report = json.loads(result.output)
    file_report = json.loads(output_path.read_text(encoding="utf-8"))
    assert file_report == stdout_report
    jsonschema.validate(instance=file_report, schema=load_schema())
    assert file_report["pilot_status"] == "PASS_METADATA_ONLY"
    assert file_report["connection"]["metadata_format_detected"] == "zotero_api_json"
