# Paper Real Zotero Metadata-Only Pilot

Status: entrypoint ready; real metadata read requires connection parameters.

This pilot is the first authorized real paper step. It only reads a
user-provided Zotero metadata export file. It does not discover or read Zotero
attachments, local Zotero storage, PDF files, full text, Obsidian notes,
private RAG sources, redacted excerpts, live WriteLab, browser/CDP, cloud
services, or API tokens.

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

## Scope Limits

The pilot is intentionally scoped for a small metadata-only trial, not whole
library ingestion. Reports include a machine-readable `scope_limits` object.
By default:

- `max_export_bytes`: 5 MiB
- `max_items`: 500 metadata records

If the export file exceeds the size limit, the report returns `BLOCKED` with
`metadata_export_size_limit_exceeded`. If the parsed metadata record count
exceeds the item limit, the report returns `BLOCKED` with
`metadata_export_item_count_limit_exceeded`.

## File Type And Encoding Guard

The pilot only accepts text metadata exports. It blocks obvious non-metadata
file types before reading content, including:

- PDF and Office documents: `.pdf`, `.doc`, `.docx`
- Zotero or EndNote databases/libraries: `.sqlite`, `.sqlite3`, `.db`, `.enl`
- Archives: `.zip`

If a remaining candidate metadata file cannot be decoded as UTF-8 text, the
report returns `ZOTERO_METADATA_CONNECTION_REQUIRED` with
`unsupported_or_non_utf8_metadata_export`.

Candidate exports that parse but contain no recognizable metadata records return
`ZOTERO_METADATA_CONNECTION_REQUIRED` with
`empty_or_unrecognized_metadata_export`; an empty metadata summary is never
treated as a successful pilot.

## Supported Export Formats

The pilot currently accepts JSON metadata exports, local BibTeX metadata
exports, and local RIS metadata exports. It detects the export shape and records
it in `connection.metadata_format_detected`:

- `zotero_api_json`: Zotero API-style JSON or an `items[].data` wrapper.
- `better_bibtex_json`: Better BibTeX JSON containing `citationKey` or
  `citekey`.
- `csl_json`: CSL JSON containing `id` plus `type` or `title`.
- `zotero_metadata_json`: generic JSON metadata accepted by the local
  metadata-only normalizer.
- `bibtex`: local BibTeX text export parsed by the metadata-only parser.
- `ris`: local RIS text export parsed by the metadata-only parser.

RDF/XML is detected but not parsed by this pilot. It returns
`ZOTERO_METADATA_CONNECTION_REQUIRED` with `unsupported_metadata_format:rdf`
until a dedicated safe parser is implemented and reviewed.

BibTeX support is intentionally narrow. The parser only extracts metadata
fields needed for counts, fingerprints, and redacted samples. Malformed or empty
BibTeX returns `ZOTERO_METADATA_CONNECTION_REQUIRED` with
`malformed_or_empty_bibtex_export`.

RIS support is also intentionally narrow. The parser requires `TY` and `ER`
record boundaries and only extracts metadata fields needed for counts,
fingerprints, and redacted samples. Malformed or empty RIS returns
`ZOTERO_METADATA_CONNECTION_REQUIRED` with `malformed_or_empty_ris_export`.

## Allowed Output

The report contains counts, fingerprints, redacted samples, and an
EvidenceManifest. It does not dump the user's full library into reports.
The EvidenceManifest repeats `metadata_format_detected`, `scope_limits`, and
`final_acceptance_claimed=false` so reviewers can check the boundary from the
manifest without relying only on top-level report fields.
For `PASS_METADATA_ONLY` reports, these EvidenceManifest boundary fields are
schema-gated: missing `metadata_format_detected`, missing `scope_limits`, or
`final_acceptance_claimed=true` is invalid report output.
The manifest record shape is also schema-gated: source records must remain
`zotero_metadata` / `metadata_only` fingerprint records, retrieval records only
carry redacted sample booleans and fingerprints, and redaction records must stay
`blocked` / `pass`.
The EvidenceManifest and its source records are closed shapes; extra fields such
as `paragraph_text` or `zotero_attachment_path` are invalid even if the required
metadata-only fields are present.
The top-level report shape is closed as well; raw content fields are invalid at
the report root and cannot be hidden outside the EvidenceManifest.
`metadata_summary.redacted_samples` is also a closed metadata-only shape. Each
sample may contain only `item_fingerprint`, `item_type`, `year`, `has_doi`, and
`has_url`; raw fields such as `title`, `abstract`, or attachment paths are
invalid in summary evidence.
`authorization_result` is a closed decision summary as well. Reports may include
only `allowed`, `status`, `human_required`, `authorization_id`, and `reasons`;
the raw RuntimeAuthorization packet must stay outside report evidence.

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

- `abstract`
- `abstractNote`
- `annote`
- `annotation`
- `annotations`
- `attachment`
- `attachmentPath`
- `zotero_attachment_path`
- `localLibraryPath`
- `local-url`
- `itemURI`
- `path`
- `storage`
- `uri`
- `pdf_text`
- `pdf_full_text`
- `full_text`
- `paragraph_text`
- `note`
- `notes`
- RIS `AB`, `N1`, `N2`, `NT`, `L1`, and `L4` fields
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
