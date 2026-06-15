from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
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
    assert report["source_available"] is True
    assert report["human_required"] is False
    assert report["metadata_summary"]["item_count"] == 1
    assert report["metadata_summary"]["metadata_fingerprints"][0].startswith("sha256:")
    assert "Real Metadata Only Export" not in json.dumps(
        report["metadata_summary"]["redacted_samples"],
        ensure_ascii=False,
    )
    assert report["privacy_boundary"]["pdf_read"] is False
    assert report["evidence_manifest"]["raw_sensitive_fields_absent"] is True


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
    assert report["metadata_summary"]["item_count"] == 1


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
