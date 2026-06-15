# Paper Real Zotero Metadata-Only Pilot

Status: entrypoint ready; real metadata read requires connection parameters.

This pilot is the first authorized real paper step. It only reads a
user-provided Zotero metadata export file. It does not read Zotero attachments,
PDF files, full text, Obsidian notes, private RAG sources, redacted excerpts,
live WriteLab, browser/CDP, cloud services, or API tokens.

## CLI

```powershell
$env:PYTHONPATH='src'
$env:PAPER_RUNTIME_AUTHORIZATION_DECISION_PATH='<decision-json>'
$env:ZOTERO_METADATA_SOURCE_MODE='export_file'
$env:ZOTERO_METADATA_EXPORT_PATH='<zotero-metadata-export-json>'
python -m ai_workflow_hub.cli paper real-zotero-metadata-pilot `
  --output paper-real-zotero-metadata-only-pilot.json
```

The same values can be passed with:

- `--authorization-decision`
- `--source-mode export_file`
- `--export-path`

## Required Inputs

- Human RuntimeAuthorization decision JSON from
  `paper real-pilot-authorize-metadata`.
- `ZOTERO_METADATA_SOURCE_MODE=export_file`.
- A user-provided metadata export file.

If any required input is missing, the report returns
`ZOTERO_METADATA_CONNECTION_REQUIRED`.

## Allowed Output

The report contains counts, fingerprints, redacted samples, and an
EvidenceManifest. It does not dump the user's full library into reports.

Allowed metadata fields include:

- `item_key`
- `item_type`
- `title`
- `creators`
- `year`
- `date`
- `publication_title`
- `publisher`
- `doi`
- `isbn`
- `url`
- `tags`
- `collections`
- `citation_key`

## Blocked

The pilot fails closed if the export contains fields such as:

- `zotero_attachment_path`
- `pdf_text`
- `pdf_full_text`
- `full_text`
- `paragraph_text`
- `private_notes_raw`
- `matched_text`
- `text_span`
- `writelab_token`

Unsupported connection modes, including Web API, cloud sync, browser/CDP, or
direct Zotero storage access, are not authorized by this pilot.

## Non-Claims

This pilot entrypoint does not mean:

- PDF or attachment access is allowed
- Obsidian or private RAG access is allowed
- live WriteLab is allowed
- final governance acceptance has been reached
- a missing export file can be treated as success
