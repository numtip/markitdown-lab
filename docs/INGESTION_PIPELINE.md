# Ingestion Pipeline

## Overview

The lab now behaves like a lightweight local ingestion platform:

1. Scan an input file or directory.
2. Collect file metadata and compute a SHA-256 digest.
3. Decide whether the file is supported, duplicate, or already indexed.
4. Convert with MarkItDown.
5. Write Markdown to `output/markdown/` or an OCR placeholder to `output/ocr_queue/`.
6. Split body text into chunks.
7. Optionally generate local embeddings for each chunk.
8. Persist rows in `output/index.db`.
9. Export `output/MANIFEST.csv`, `output/MANIFEST.json`, and `output/chunks.jsonl`.
10. Write a readable summary in `logs/conversion_report.md`.

## SQLite Tables

### `files`

One row per source file. Tracks metadata, status, duplicate flags, output paths, and counts.

### `chunks`

One row per markdown chunk. Stores the chunk text, chunk hash, and file reference.

### `embeddings`

One row per embedded chunk. Stores the model name, vector dimensions, and binary vector blob.

### `duplicate_relationships`

One row per duplicate file. Links a duplicate file row to its canonical file row.

### `failed_files`

One row per file that could not be ingested. Captures the stage and reason.

## Profiles

- `fast`: smallest operational footprint.
- `archive`: general-purpose local indexing.
- `ai-ready`: frontmatter plus chunk embeddings.

## Watch Mode

Watch mode defaults to `input/dropbox/` when no input path is supplied. It polls for new or changed files and keeps updating the SQLite index and manifests locally.

## OCR Queue

Scanned PDFs, images, and audio files that do not yield extracted text are written to `output/ocr_queue/` as placeholder Markdown. This keeps the pipeline ready for a later OCR or transcription pass without installing heavy OCR dependencies now.