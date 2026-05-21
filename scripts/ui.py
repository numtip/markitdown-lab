#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from query_layer import QueryService


st.set_page_config(page_title="MarkItDown Lab", layout="wide")
st.title("MarkItDown Lab")
st.caption("Local ingestion index, semantic search, job history, and embedding inspection")

default_db = Path("output/index.db")
db_path = Path(st.sidebar.text_input("SQLite DB path", value=str(default_db)))
embed_model = st.sidebar.text_input("Optional embedding model", value="")

if not db_path.exists():
    st.info("Run the ingestion pipeline first so the SQLite index exists.")
    st.stop()

service = QueryService(db_path, embed_model=embed_model or None)

try:
    summary = service.db_summary()
    cols = st.columns(6)
    cols[0].metric("Files", summary["files"])
    cols[1].metric("Chunks", summary["chunks"])
    cols[2].metric("Embeddings", summary["embeddings"])
    cols[3].metric("Failed", summary["failed"])
    cols[4].metric("Runs", summary["runs"])
    cols[5].metric("DB MB", f"{summary['db_bytes'] / 1_000_000:.2f}")

    tabs = st.tabs(["Search", "Files", "Chunks", "Failures", "Runs", "Embeddings"])

    with tabs[0]:
        query_text = st.text_input("Search chunks", value="")
        controls = st.columns(4)
        limit = controls[0].slider("Limit", 1, 50, 10)
        extension = controls[1].text_input("Extension filter", value="")
        status = controls[2].text_input("Status filter", value="")
        include_duplicates = controls[3].checkbox("Include duplicates", value=False)
        if query_text:
            results = service.search(
                query_text,
                limit=limit,
                extension=extension or None,
                status=status or None,
                include_duplicates=include_duplicates,
            )
            df = pd.DataFrame([{
                "score": hit.score,
                "relative_path": hit.relative_path,
                "status": hit.status,
                "chunk_index": hit.chunk_index,
                "text": hit.text[:200],
                "embedding_model": hit.embedding_model,
            } for hit in results])
            st.dataframe(df, use_container_width=True)
            if results:
                selected = st.selectbox("Inspect chunk", options=[hit.chunk_id for hit in results])
                preview = service.embedding_preview(int(selected))
                if preview:
                    st.json(preview)
        else:
            st.info("Enter a search query to inspect semantic results.")

    with tabs[1]:
        st.dataframe(pd.DataFrame([dict(row) for row in service.list_files(500)]), use_container_width=True)

    with tabs[2]:
        st.dataframe(pd.DataFrame([dict(row) for row in service.list_chunks(500)]), use_container_width=True)

    with tabs[3]:
        st.dataframe(pd.DataFrame([dict(row) for row in service.list_failures(200)]), use_container_width=True)

    with tabs[4]:
        st.dataframe(pd.DataFrame([dict(row) for row in service.list_runs(50)]), use_container_width=True)

    with tabs[5]:
        st.dataframe(pd.DataFrame([dict(row) for row in service.list_embeddings(200)]), use_container_width=True)
finally:
    service.close()
