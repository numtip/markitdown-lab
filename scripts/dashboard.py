#!/usr/bin/env python3
"""
Enhanced MarkItDown Lab Dashboard

Includes:
- Hybrid search (keyword + semantic)
- Retrieval quality metrics
- Context pack generation
- Ingestion analytics
- Benchmark dashboard
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from context_packs import BudgetCalculator, ContextPackGenerator, TokenBudget
from hybrid_retrieval import HybridRetriever
from ingestion_analytics import IngestionAnalyzer
from query_layer import QueryService
from retrieval_quality import RetrievalBenchmark, RetrievalQualityAnalyzer


st.set_page_config(page_title="MarkItDown Lab Enhanced", layout="wide", initial_sidebar_state="expanded")

st.markdown("# 🚀 MarkItDown Lab Enhanced")
st.markdown("Local ingestion, hybrid retrieval, analytics, and context pack generation")

# ===== SIDEBAR CONFIGURATION =====
st.sidebar.markdown("## ⚙️ Configuration")

default_db = Path("output/index.db")
db_path = Path(st.sidebar.text_input("SQLite DB path", value=str(default_db)))
embed_model = st.sidebar.text_input("Embedding model", value="")
embed_model_val = embed_model if embed_model else None

if not db_path.exists():
    st.error("❌ Database not found. Run ingestion pipeline first.")
    st.stop()

# Initialize services
try:
    query_service = QueryService(db_path, embed_model=embed_model_val)
    hybrid_retriever = HybridRetriever(db_path, embed_model=embed_model_val)
    analytics_analyzer = IngestionAnalyzer(db_path)
    quality_analyzer = RetrievalQualityAnalyzer(db_path, embed_model=embed_model_val)
except Exception as e:
    st.error(f"❌ Failed to initialize services: {e}")
    st.stop()

# ===== TAB NAVIGATION =====
tabs = st.tabs([
    "📊 Dashboard",
    "🔍 Hybrid Search",
    "📈 Quality Metrics",
    "📦 Context Packs",
    "📉 Analytics",
    "🧪 Benchmarks",
    "📁 Files",
])

# ===== TAB 1: DASHBOARD =====
with tabs[0]:
    st.markdown("## System Summary")
    
    try:
        summary = query_service.db_summary()
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        col1.metric("📄 Files", summary["files"])
        col2.metric("📦 Chunks", summary["chunks"])
        col3.metric("🧠 Embeddings", summary["embeddings"])
        col4.metric("❌ Failed", summary["failed"])
        col5.metric("📊 Runs", summary["runs"])
        col6.metric("💾 DB Size", f"{summary['db_bytes'] / 1_000_000:.1f} MB")
        
        st.markdown("---")
        
        # Quick analytics preview
        st.markdown("### Quick Analytics")
        analytics = analytics_analyzer.analyze_current_state()
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Duplicate Ratio", f"{analytics.duplicate_ratio:.1f}%")
        col2.metric("Embedding Coverage", f"{analytics.embedded_ratio:.1f}%")
        col3.metric("Avg Chunk Size", f"{analytics.chunk_metrics.avg_chunk_size:.0f} chars")
        col4.metric("Est. Tokens", f"{analytics.chunk_metrics.total_tokens:,}")
        
    except Exception as e:
        st.error(f"Dashboard error: {e}")


# ===== TAB 2: HYBRID SEARCH =====
with tabs[1]:
    st.markdown("## 🔍 Hybrid Retrieval (Keyword + Semantic)")
    
    col1, col2 = st.columns([3, 1])
    query_text = col1.text_input("Search query", placeholder="Enter your query...")
    limit = col2.slider("Results", 1, 50, 10)
    
    if query_text:
        col1, col2, col3, col4 = st.columns(4)
        keyword_weight = col1.slider("Keyword Weight", 0.0, 1.0, 0.4)
        semantic_weight = col3.slider("Semantic Weight", 0.0, 1.0, 0.6)
        include_dups = col2.checkbox("Include Duplicates", False)
        rerank = col4.checkbox("Rerank Results", True)
        
        if st.button("🔍 Search", use_container_width=True):
            with st.spinner("Searching..."):
                try:
                    # Hybrid search
                    results = hybrid_retriever.hybrid_search(
                        query_text,
                        limit=limit,
                        keyword_weight=keyword_weight,
                        semantic_weight=semantic_weight,
                        exclude_duplicates=not include_dups,
                        rerank=rerank,
                    )
                    
                    st.success(f"✅ Found {len(results)} results")
                    
                    # Results table
                    df_data = []
                    for r in results:
                        df_data.append({
                            "Chunk ID": r.chunk_id,
                            "File": r.filename,
                            "BM25": f"{r.bm25_score:.3f}",
                            "Semantic": f"{r.semantic_score:.3f}",
                            "Hybrid": f"{r.hybrid_score:.3f}",
                            "Size": f"{r.char_length} chars",
                        })
                    
                    st.dataframe(pd.DataFrame(df_data), use_container_width=True)
                    
                    # Detailed view
                    st.markdown("### Detailed Results")
                    for i, result in enumerate(results, 1):
                        with st.expander(f"[{i}] {result.filename} - Score: {result.hybrid_score:.3f}"):
                            st.markdown(f"**Hybrid Score**: {result.hybrid_score:.4f}")
                            st.markdown(f"**BM25 (Keyword)**: {result.bm25_score:.4f}")
                            st.markdown(f"**Semantic**: {result.semantic_score:.4f}")
                            st.markdown(f"**Path**: `{result.relative_path}`")
                            st.markdown("---")
                            st.text(result.text[:500] + "..." if len(result.text) > 500 else result.text)
                
                except Exception as e:
                    st.error(f"Search error: {e}")


# ===== TAB 3: QUALITY METRICS =====
with tabs[2]:
    st.markdown("## 📈 Retrieval Quality Metrics")
    
    query_text = st.text_input("Query for quality analysis", placeholder="Enter query...")
    limit = st.slider("Results to analyze", 1, 50, 15)
    
    if query_text and st.button("📊 Analyze Quality", use_container_width=True):
        with st.spinner("Analyzing quality metrics..."):
            try:
                results = hybrid_retriever.hybrid_search(query_text, limit=limit)
                
                # Convert to quality analyzer format
                result_dicts = [
                    {
                        "chunk_id": r.chunk_id,
                        "file_id": r.file_id,
                        "filename": r.filename,
                        "char_length": r.char_length,
                        "text": r.text,
                        "score": r.hybrid_score,
                        "embedding_model": r.embedding_model,
                        "embedding_dims": r.embedding_dims,
                        "is_duplicate": r.is_duplicate,
                    }
                    for r in results
                ]
                
                metrics = quality_analyzer.analyze_retrieval(query_text, result_dicts, include_overlap=True)
                
                # Display metrics
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Avg Relevance", f"{metrics.avg_relevance:.3f}")
                col2.metric("Avg Hybrid Score", f"{metrics.avg_hybrid_score:.3f}")
                col3.metric("Max Overlap", f"{metrics.max_overlap_ratio:.1%}")
                col4.metric("Duplicate Rate", f"{metrics.duplicate_rate:.1%}")
                
                st.markdown("---")
                
                # Chunk metrics table
                st.markdown("### Per-Chunk Metrics")
                chunk_df = pd.DataFrame([
                    {
                        "Chunk": m.chunk_id,
                        "File": m.filename,
                        "Relevance": f"{m.relevance_score:.3f}",
                        "BM25": f"{m.bm25_score:.3f}",
                        "Semantic": f"{m.semantic_score:.3f}",
                        "Combined": f"{m.combined_score:.3f}",
                        "Overlaps": m.overlap_count,
                        "Overlap %": f"{m.overlap_ratio:.1%}",
                    }
                    for m in metrics.chunk_metrics
                ])
                st.dataframe(chunk_df, use_container_width=True)
                
                # Export option
                if st.button("💾 Export Metrics as JSON"):
                    metrics_json = json.dumps({
                        "query": metrics.query,
                        "num_results": metrics.num_results,
                        "avg_relevance": metrics.avg_relevance,
                        "avg_hybrid_score": metrics.avg_hybrid_score,
                        "max_overlap_ratio": metrics.max_overlap_ratio,
                        "duplicate_rate": metrics.duplicate_rate,
                    }, indent=2)
                    st.download_button(
                        "Download JSON",
                        metrics_json,
                        f"metrics_{query_text[:20]}.json",
                        "application/json"
                    )
                
            except Exception as e:
                st.error(f"Quality analysis error: {e}")


# ===== TAB 4: CONTEXT PACKS =====
with tabs[3]:
    st.markdown("## 📦 Context Pack Generation")
    
    query_text = st.text_input("Query for context pack", placeholder="Enter your query...")
    col1, col2, col3 = st.columns(3)
    limit = col1.slider("Max chunks to include", 1, 50, 20)
    budget_type = col2.selectbox("LLM Model", [
        "GPT-3.5 (2K tokens)",
        "GPT-4 (4K tokens)",
        "Codex (4K tokens)",
        "Claude Sonnet (8K tokens)",
        "Custom",
    ])
    
    if budget_type == "Custom":
        custom_tokens = col3.number_input("Custom token budget", 1000, 100000, 4000)
        budget = TokenBudget(total_tokens=custom_tokens)
    else:
        budget_map = {
            "GPT-3.5 (2K tokens)": BudgetCalculator.gpt35_api_call(2048),
            "GPT-4 (4K tokens)": BudgetCalculator.gpt4_api_call(4096),
            "Codex (4K tokens)": BudgetCalculator.codex_completion(4000),
            "Claude Sonnet (8K tokens)": BudgetCalculator.claude_sonnet(8000),
        }
        budget = budget_map[budget_type]
    
    if query_text and st.button("📦 Generate Pack", use_container_width=True):
        with st.spinner("Generating context pack..."):
            try:
                results = hybrid_retriever.hybrid_search(query_text, limit=limit)
                
                result_dicts = [
                    {
                        "chunk_id": r.chunk_id,
                        "file_id": r.file_id,
                        "filename": r.filename,
                        "relative_path": r.relative_path,
                        "source_path": r.source_path,
                        "text": r.text,
                        "score": r.hybrid_score,
                        "embedding_model": r.embedding_model,
                        "embedding_dims": r.embedding_dims,
                        "is_duplicate": r.is_duplicate,
                    }
                    for r in results
                ]
                
                generator = ContextPackGenerator()
                pack = generator.generate_pack(
                    query_text,
                    result_dicts,
                    budget=budget,
                    include_metadata=True,
                )
                
                # Display pack info
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Chunks Included", len(pack.chunks))
                col2.metric("Tokens Used", pack.total_tokens)
                col3.metric("Budget Available", budget.available_for_context)
                col4.metric("Coverage", f"{pack.coverage_pct:.1f}%")
                
                st.markdown("---")
                
                # Export formats
                st.markdown("### Export Formats")
                col1, col2, col3 = st.columns(3)
                
                if col1.button("📄 Markdown"):
                    md_buf = io.StringIO()
                    temp_path = Path(md_buf.name) if hasattr(md_buf, 'name') else Path("/tmp/temp.md")
                    generator.export_as_markdown(pack, temp_path)
                    with open(temp_path, "r") as f:
                        content = f.read()
                    st.download_button("Download Markdown", content, f"context_{query_text[:20]}.md", "text/markdown")
                
                if col2.button("📋 JSON"):
                    json_buf = io.StringIO()
                    temp_path = Path(json_buf.name) if hasattr(json_buf, 'name') else Path("/tmp/temp.json")
                    generator.export_as_json(pack, temp_path)
                    with open(temp_path, "r") as f:
                        content = f.read()
                    st.download_button("Download JSON", content, f"context_{query_text[:20]}.json", "application/json")
                
                if col3.button("📊 JSONL"):
                    jsonl_buf = io.StringIO()
                    temp_path = Path(jsonl_buf.name) if hasattr(jsonl_buf, 'name') else Path("/tmp/temp.jsonl")
                    generator.export_as_jsonl(pack, temp_path)
                    with open(temp_path, "r") as f:
                        content = f.read()
                    st.download_button("Download JSONL", content, f"context_{query_text[:20]}.jsonl", "application/jsonl")
                
                st.markdown("---")
                
                # Preview
                st.markdown("### Pack Preview")
                for i, chunk in enumerate(pack.chunks[:3], 1):
                    with st.expander(f"Chunk {i}: {chunk.filename}"):
                        st.markdown(f"**Tokens**: {chunk.token_count} | **Relevance**: {chunk.relevance_score:.3f}")
                        st.text(chunk.text[:300] + "..." if len(chunk.text) > 300 else chunk.text)
            
            except Exception as e:
                st.error(f"Context pack generation error: {e}")


# ===== TAB 5: ANALYTICS =====
with tabs[4]:
    st.markdown("## 📉 Ingestion Analytics")
    
    if st.button("🔄 Refresh Analytics", use_container_width=True):
        with st.spinner("Analyzing ingestion state..."):
            try:
                analytics = analytics_analyzer.analyze_current_state()
                
                # Summary metrics
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Files", analytics.total_files)
                col2.metric("Total Size", f"{analytics.total_bytes / 1_000_000:.1f} MB")
                col3.metric("Total Chunks", analytics.chunk_metrics.total_chunks)
                col4.metric("Est. Tokens", f"{analytics.chunk_metrics.total_tokens:,}")
                
                st.markdown("---")
                
                # File type statistics
                st.markdown("### File Type Statistics")
                file_stats = []
                for ext, stat in analytics.file_type_stats.items():
                    file_stats.append({
                        "Extension": ext,
                        "Count": stat.count,
                        "Size (MB)": stat.total_bytes / 1_000_000,
                        "Chunks": stat.total_chunks,
                        "Success %": f"{stat.success_rate:.1f}%",
                        "Avg Chunks/File": f"{stat.avg_chunks_per_file:.1f}",
                    })
                st.dataframe(pd.DataFrame(file_stats), use_container_width=True)
                
                st.markdown("---")
                
                # Chunk distribution
                st.markdown("### Chunk Metrics")
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Avg Size", f"{analytics.chunk_metrics.avg_chunk_size:.0f} chars")
                col2.metric("Median Size", f"{analytics.chunk_metrics.median_chunk_size:.0f} chars")
                col3.metric("Min/Max", f"{analytics.chunk_metrics.min_chunk_size}/{analytics.chunk_metrics.max_chunk_size}")
                col4.metric("Embedded", f"{analytics.embedded_ratio:.1f}%")
                
                st.markdown("---")
                
                # Failures
                if analytics.failures.total_failed > 0:
                    st.markdown("### Failure Analysis")
                    col1, col2 = st.columns(2)
                    
                    col1.metric("Failed Files", analytics.failures.total_failed)
                    
                    if analytics.failures.recent_failures:
                        col2.write("**Recent Failures:**")
                        for failure in analytics.failures.recent_failures[:5]:
                            st.text(f"- {failure['filename']}: {failure['reason']}")
                
                # Export analytics
                if st.button("💾 Export Analytics as JSON"):
                    analytics_json = json.dumps({
                        "total_files": analytics.total_files,
                        "total_bytes": analytics.total_bytes,
                        "duplicate_ratio_pct": analytics.duplicate_ratio,
                        "embedded_ratio_pct": analytics.embedded_ratio,
                    }, indent=2)
                    st.download_button(
                        "Download JSON",
                        analytics_json,
                        "analytics.json",
                        "application/json"
                    )
                
            except Exception as e:
                st.error(f"Analytics error: {e}")


# ===== TAB 6: BENCHMARKS =====
with tabs[5]:
    st.markdown("## 🧪 Retrieval Benchmarks")
    
    st.markdown("Run quality benchmarks across multiple queries.")
    
    benchmark_queries = st.text_area(
        "Benchmark queries (one per line)",
        value="design patterns\narchitecture\nperformance\nerror handling\ntesting strategies",
        height=150
    )
    
    limit = st.slider("Results per query", 1, 30, 10)
    
    if st.button("🚀 Run Benchmark", use_container_width=True):
        with st.spinner("Running benchmark..."):
            try:
                queries = [q.strip() for q in benchmark_queries.split("\n") if q.strip()]
                
                benchmark = RetrievalBenchmark(db_path, embed_model=embed_model_val)
                benchmark.run_benchmark(queries, query_service, limit=limit)
                
                summary = benchmark.get_summary()
                
                # Results
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Queries", summary.get("total_queries", 0))
                col2.metric("Avg Results", f"{summary.get('avg_results_per_query', 0):.1f}")
                col3.metric("Avg Relevance", f"{summary.get('avg_avg_relevance', 0):.3f}")
                col4.metric("Avg Dup Rate", f"{summary.get('avg_duplicate_rate', 0)*100:.1f}%")
                
                st.markdown("---")
                
                # Query results table
                st.markdown("### Per-Query Results")
                query_results = summary.get("queries", [])
                if query_results:
                    results_df = pd.DataFrame(query_results)
                    st.dataframe(results_df, use_container_width=True)
                
                benchmark.close()
                
            except Exception as e:
                st.error(f"Benchmark error: {e}")


# ===== TAB 7: FILES =====
with tabs[6]:
    st.markdown("## 📁 File Browser")
    
    try:
        # Get files from database
        cur = query_service.db.conn.execute("""
            SELECT
                file_id,
                filename,
                relative_path,
                size_bytes,
                status,
                chunk_count,
                is_duplicate
            FROM files
            ORDER BY file_id DESC
            LIMIT 100
        """)
        
        files = []
        for row in cur.fetchall():
            files.append({
                "ID": row["file_id"],
                "Filename": row["filename"],
                "Path": row["relative_path"],
                "Size": f"{row['size_bytes'] / 1000:.1f} KB",
                "Chunks": row["chunk_count"],
                "Status": row["status"],
                "Duplicate": "Yes" if row["is_duplicate"] else "No",
            })
        
        st.dataframe(pd.DataFrame(files), use_container_width=True)
        
    except Exception as e:
        st.error(f"File browser error: {e}")


# ===== CLEANUP =====
try:
    query_service.close()
    hybrid_retriever.close()
    analytics_analyzer.close()
    quality_analyzer.close()
except Exception:
    pass
