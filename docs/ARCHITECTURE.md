# Architecture

## Goal

Keep the pipeline local-first and simple: scan a folder, extract metadata, convert with MarkItDown, write deterministic Markdown, and emit machine-readable ingestion artifacts for Git-based workflows.

## Flow

1. Discover files from an input file or directory.
2. Compute source metadata and SHA-256 hashes before conversion.
3. Detect duplicate content hashes and mark duplicate rows without regenerating Markdown.
4. Convert unique files with MarkItDown.
5. Write Markdown outputs under `output/markdown/`.
6. Add optional YAML frontmatter when requested.
7. Split extracted Markdown into chunk records and write `output/chunks.jsonl`.
8. Emit `output/MANIFEST.csv` and `output/MANIFEST.json` for downstream ingestion.
9. Write OCR placeholders for PDF/image/audio files when extraction fails.
10. Summarize the run in `logs/conversion_report.md` and the log file under `logs/`.

## Output Layout

- `output/markdown/` for generated Markdown
- `output/MANIFEST.csv` and `output/MANIFEST.json` for file-level metadata
- `output/chunks.jsonl` for chunk-level text records
- `output/ocr_placeholders/` for OCR-ready stubs
- `logs/conversion_report.md` for a readable summary

## Manifest Fields

Core fields include:

- `filename`
- `extension`
- `size_bytes`
- `modified_time`
- `sha256`
- `markdown_path`
- `status`
- `is_duplicate`
- `duplicate_of`
- `chunk_count`
- `ocr_placeholder_path`

## Design Notes

- The wrapper avoids hidden network dependencies.
- The Markdown output path is deterministic from the relative source path.
- Duplicate detection is based on content hash, not file name.
- Chunking is intentionally simple and paragraph-aware so it stays easy to reason about and diff.