# Local UI

## Purpose

Provide a lightweight local browser UI for the ingestion index so files, chunks, failures, runs, and embeddings can be inspected without opening SQLite manually.

## Stack

The UI uses Streamlit because it is simple to run locally and easy to keep close to the Python query layer.

## Pages

- Search
- Files
- Chunks
- Failures
- Runs
- Embeddings

## Search Experience

The search page lets you:

- enter a semantic query
- filter by extension and status
- include or exclude duplicates
- inspect a selected chunk embedding preview

## Browse Experience

The table tabs expose the raw SQLite-backed rows for:

- file metadata
- chunk text and hashes
- failed-file reasons
- job history and benchmark stats
- embedding rows and vector metadata

## Run Command

```bash
streamlit run scripts/ui.py
```

## Design Notes

- Keep the UI read-only.
- Do not reimplement ingestion in the browser layer.
- Use the same SQLite file that the pipeline writes.