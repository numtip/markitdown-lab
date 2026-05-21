# Future RAG Direction

## What This Lab Provides

The pipeline now produces the core artifacts needed for a local RAG workflow:

- stable Markdown outputs
- chunk-level JSONL
- SQLite metadata index
- duplicate tracking
- failed-file tracking
- local embeddings support

## Good Next Steps

1. Add a retrieval layer that queries `output/index.db` by chunk similarity.
2. Add a small local vector search index over the embeddings table.
3. Introduce source-specific ingestion rules for PDFs, slides, and media.
4. Add a reindex command that rebuilds embeddings from stored chunks only.
5. Add a Git-friendly snapshot export for selected chunks and file metadata.

## Design Choice

Keep the platform local-first. Avoid external services for core ingestion so the same workspace can be used for offline document capture, content staging, and future agent workflows.