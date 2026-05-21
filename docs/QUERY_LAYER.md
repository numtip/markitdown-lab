# Query Layer

## Purpose

Provide a small local retrieval layer on top of `output/index.db` without adding a remote service or separate search backend.

## Capabilities

- semantic chunk search using the stored embedding model or the local hash fallback
- metadata filters for extension, status, size, and filename fragments
- duplicate-aware search that can exclude duplicate rows by default
- SQLite query helpers for files, chunks, failures, runs, and embeddings

## Search Flow

1. Load the SQLite index.
2. Resolve a local embedding backend.
3. Embed the query text.
4. Fetch candidate chunks with the requested metadata filters.
5. Rank results by cosine similarity.
6. Return chunk-level hits with file metadata for inspection or export.

## Duplicate Handling

Search excludes duplicate files by default to keep results canonical. Duplicate rows are still available when `include_duplicates` is enabled or when browsing the file table directly.

## SQLite Helpers

The query layer exposes a small set of helpers for:

- listing files
- listing chunks
- listing failures
- listing runs
- listing embeddings
- reading a single embedding preview
- summarizing database counts and sizes

## Stability Notes

- Keep query logic local and deterministic.
- Prefer SQLite joins and Python ranking over a second search engine.
- Keep the hash embedding fallback so search still works when no local sentence-transformers model is installed.