# MarkItDown Lab

Local-first document-to-Markdown pipeline for knowledge workflows, RAE experiments, and content processing.

This project wraps Microsoft MarkItDown in a small, reusable workspace that converts supported files into Markdown while preserving folder structure, logging each run, generating manifests, building a SQLite index, and continuing past failures.

## Purpose

Use this lab when you want to turn a local file drop into Markdown that can be indexed, diffed, reviewed in Git, or reused by downstream automation.

## Install

This workspace is already set up with Python 3.12 and a local virtual environment in `.venv`.

If you need to recreate it from scratch:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip setuptools wheel
.venv/bin/python -m pip install "markitdown[all]"
```

The optional extras are included so the converter can handle more formats such as PDF, DOCX, PPTX, XLSX, HTML, CSV, JSON, and supported audio/image inputs.

## Usage

Convert one file:

```bash
./scripts/convert_one.sh input/example.docx
```

Convert a folder recursively:

```bash
./scripts/convert_batch.sh input
```

Convert with YAML frontmatter:

```bash
.venv/bin/python scripts/convert.py input output --frontmatter
```

Generate embeddings and use the ai-ready profile:

```bash
.venv/bin/python scripts/convert.py input output --profile ai-ready --embed
```

Watch the dropbox folder for new files:

```bash
.venv/bin/python scripts/convert.py --watch --profile ai-ready --embed
```

Search the local index:

```bash
.venv/bin/python scripts/query.py --db-path output/index.db --query "design notes"
```

Start the local UI:

```bash
streamlit run scripts/ui.py
```

Export a bundle:

```bash
.venv/bin/python scripts/export.py --db-path output/index.db --format bundle --output-dir exports
```

Run the Python wrapper directly:

```bash
.venv/bin/python scripts/convert.py input output
```

Check the environment:

```bash
./scripts/check_env.sh
```

## Supported Workflow

1. Drop private source files into `input/`.
2. Run a conversion command.
3. Read Markdown outputs from `output/`.
4. Review run logs in `logs/`.
5. Commit only the reusable code and docs, not generated artifacts.

The wrapper preserves relative paths, sanitizes path names for safety, and keeps going if one file fails.

It also writes `output/index.db`, `output/MANIFEST.csv`, `output/MANIFEST.json`, and `output/chunks.jsonl` for downstream ingestion.

Duplicate content is detected with SHA-256 hashes. Duplicate rows are marked in the manifest and skipped from Markdown regeneration.

If extraction fails on OCR-friendly files such as PDFs or images, the pipeline writes an OCR placeholder under `output/ocr_queue/` so the file can be queued for a later OCR pass.

Available profiles:

- `fast` for quick indexing with smaller chunks and no embeddings.
- `archive` for durable local ingestion with manifests and SQLite.
- `ai-ready` for frontmatter plus chunk embeddings.

The local UI lets you browse files, chunks, failures, runs, embeddings, and semantic search results directly from the SQLite index.

## Limitations

MarkItDown is best for extraction, not perfect reconstruction.

PDF conversion can be lossy, especially on scanned documents, multi-column layouts, and files that need OCR.
Image and audio conversion depends on the installed extras and local system support, so some files may still be skipped.
Tables, slide layouts, and rich formatting may be simplified when converted to Markdown.
