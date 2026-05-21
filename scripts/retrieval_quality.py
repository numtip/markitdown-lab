#!/usr/bin/env python3
"""
Retrieval Quality Metrics Module

Tracks:
- Chunk relevance scoring
- Overlap analysis
- Duplicate retrieval detection  
- Embedding similarity scoring
"""

from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ingest_pipeline import HashEmbeddingBackend, SentenceTransformerBackend


@dataclass
class ChunkMetrics:
    """Per-chunk quality metrics."""
    chunk_id: int
    file_id: int
    filename: str
    char_length: int
    embedding_model: str
    embedding_dims: int
    
    # Relevance metrics
    relevance_score: float = 0.0  # 0-1, from query scoring
    bm25_score: float = 0.0  # BM25 keyword score
    semantic_score: float = 0.0  # Embedding cosine similarity
    combined_score: float = 0.0  # Hybrid score (0.4*bm25 + 0.6*semantic)
    
    # Overlap metrics
    overlap_count: int = 0  # How many other chunks overlap with this one
    overlap_ratio: float = 0.0  # Percentage of text that overlaps
    
    # Duplicate tracking
    is_duplicate_file: bool = False
    duplicate_of_chunk_id: int | None = None
    duplicate_score: float = 0.0  # Similarity to original (0-1)
    
    # Contextualization
    context_window_size: int = 0  # Tokens in surrounding context
    position_in_file: str = ""  # "start" | "middle" | "end"


@dataclass
class RetrievalMetrics:
    """Metrics for a single retrieval session."""
    query: str
    num_results: int = 0
    
    # Quality metrics
    avg_relevance: float = 0.0
    avg_hybrid_score: float = 0.0
    max_overlap_ratio: float = 0.0
    duplicate_rate: float = 0.0
    
    # Diversity metrics
    unique_files: int = 0
    unique_chunks: int = 0
    chunk_spread: float = 0.0  # Std dev of file IDs
    
    # Reranking efficiency
    rerank_improvement: float = 0.0  # Score delta after rerank
    rerank_changes: int = 0  # Positions changed
    
    chunk_metrics: list[ChunkMetrics] = field(default_factory=list)


class RetrievalQualityAnalyzer:
    """Analyzes retrieval quality against SQLite index."""
    
    def __init__(self, db_path: Path, embed_model: str | None = None) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.embed_model = embed_model
        self.embedding_backend = self._resolve_backend()
        
    def close(self) -> None:
        self.conn.close()
    
    def _resolve_backend(self) -> HashEmbeddingBackend | SentenceTransformerBackend | None:
        try:
            cur = self.conn.execute("SELECT model_name FROM embeddings ORDER BY id DESC LIMIT 1")
            row = cur.fetchone()
            if not row:
                return HashEmbeddingBackend()
            model_name = row["model_name"]
            if model_name == "hash-embedding-v1":
                return HashEmbeddingBackend()
            if self.embed_model:
                return SentenceTransformerBackend(self.embed_model)
            return SentenceTransformerBackend(model_name)
        except Exception:
            return HashEmbeddingBackend()
    
    def _embed_text(self, text: str) -> list[float]:
        """Get embedding vector for text."""
        backend = self.embedding_backend or HashEmbeddingBackend()
        return backend.embed(text)
    
    def _cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not vec1 or not vec2:
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _bm25_score(self, query: str, text: str) -> float:
        """Simplified BM25 scoring (keyword presence + frequency)."""
        query_terms = set(query.lower().split())
        text_lower = text.lower()
        
        score = 0.0
        for term in query_terms:
            # Exact term match
            if term in text_lower:
                freq = text_lower.count(term)
                # BM25-like boost: log(1 + freq)
                score += math.log(1.0 + freq)
        
        # Normalize by text length
        return score / (1.0 + math.log(len(text.split())))
    
    def _calculate_text_overlap(self, text1: str, text2: str) -> float:
        """Calculate Jaccard similarity between two texts (word-level)."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 and not words2:
            return 1.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0
    
    def _get_chunk_text(self, chunk_id: int) -> str | None:
        """Get chunk text from output/chunks.jsonl."""
        try:
            chunks_file = Path(self.db_path).parent / "chunks.jsonl"
            if not chunks_file.exists():
                return None
            
            with open(chunks_file, "r") as f:
                for line in f:
                    record = json.loads(line)
                    if record.get("chunk_id") == chunk_id:
                        return record.get("text", "")
        except Exception:
            pass
        
        return None
    
    def analyze_retrieval(
        self,
        query: str,
        results: list[dict[str, Any]],
        include_overlap: bool = True,
        rerank: bool = False,
    ) -> RetrievalMetrics:
        """Analyze retrieval results for quality metrics."""
        
        metrics = RetrievalMetrics(query=query, num_results=len(results))
        
        if not results:
            return metrics
        
        # Get query embedding for semantic scoring
        query_embedding = self._embed_text(query) if self.embedding_backend else None
        
        chunk_metrics_list: list[ChunkMetrics] = []
        scores_before_rerank: list[float] = []
        
        for i, result in enumerate(results):
            chunk_id = result.get("chunk_id", 0)
            file_id = result.get("file_id", 0)
            filename = result.get("filename", "")
            char_length = result.get("char_length", 0)
            text = result.get("text", "")
            embedding_model = result.get("embedding_model", "unknown")
            embedding_dims = result.get("embedding_dims", 0)
            is_duplicate = result.get("is_duplicate", False)
            
            # Calculate BM25 score
            bm25 = self._bm25_score(query, text)
            
            # Calculate semantic score
            semantic = 0.0
            if query_embedding and result.get("embedding"):
                semantic = self._cosine_similarity(query_embedding, result["embedding"])
            
            # Combined hybrid score
            combined = 0.4 * bm25 + 0.6 * semantic
            scores_before_rerank.append(combined)
            
            # Overlap analysis
            overlap_count = 0
            overlap_ratio = 0.0
            if include_overlap:
                chunk_text = self._get_chunk_text(chunk_id)
                if chunk_text:
                    for other_result in results:
                        if other_result.get("chunk_id") != chunk_id:
                            other_text = self._get_chunk_text(other_result.get("chunk_id", 0))
                            if other_text:
                                sim = self._calculate_text_overlap(chunk_text, other_text)
                                if sim > 0.5:  # Significant overlap threshold
                                    overlap_count += 1
                                    overlap_ratio = max(overlap_ratio, sim)
            
            chunk_m = ChunkMetrics(
                chunk_id=chunk_id,
                file_id=file_id,
                filename=filename,
                char_length=char_length,
                embedding_model=embedding_model,
                embedding_dims=embedding_dims,
                relevance_score=result.get("score", 0.0),
                bm25_score=bm25,
                semantic_score=semantic,
                combined_score=combined,
                overlap_count=overlap_count,
                overlap_ratio=overlap_ratio,
                is_duplicate_file=is_duplicate,
            )
            chunk_metrics_list.append(chunk_m)
        
        # Finalize retrieval metrics
        metrics.chunk_metrics = chunk_metrics_list
        metrics.unique_chunks = len(set(r.get("chunk_id") for r in results))
        metrics.unique_files = len(set(r.get("file_id") for r in results))
        metrics.duplicate_rate = sum(1 for m in chunk_metrics_list if m.is_duplicate_file) / len(chunk_metrics_list) if chunk_metrics_list else 0.0
        
        if chunk_metrics_list:
            metrics.avg_relevance = sum(m.relevance_score for m in chunk_metrics_list) / len(chunk_metrics_list)
            metrics.avg_hybrid_score = sum(m.combined_score for m in chunk_metrics_list) / len(chunk_metrics_list)
            metrics.max_overlap_ratio = max(m.overlap_ratio for m in chunk_metrics_list)
        
        # Reranking metrics (if enabled)
        if rerank and len(chunk_metrics_list) > 1:
            scores_after_rerank = sorted([m.combined_score for m in chunk_metrics_list], reverse=True)
            metrics.rerank_improvement = scores_after_rerank[0] - scores_before_rerank[0] if scores_before_rerank else 0.0
            metrics.rerank_changes = sum(1 for i, _ in enumerate(scores_before_rerank) if i < len(scores_after_rerank) and scores_before_rerank[i] != scores_after_rerank[i])
        
        # Spread metric (position diversity)
        if metrics.unique_files > 1:
            file_ids = [m.file_id for m in chunk_metrics_list]
            mean_id = sum(file_ids) / len(file_ids)
            variance = sum((fid - mean_id) ** 2 for fid in file_ids) / len(file_ids)
            metrics.chunk_spread = math.sqrt(variance) if variance > 0 else 0.0
        
        return metrics
    
    def export_metrics(self, metrics: RetrievalMetrics, output_path: Path) -> None:
        """Export retrieval metrics to JSON."""
        data = {
            "query": metrics.query,
            "num_results": metrics.num_results,
            "avg_relevance": round(metrics.avg_relevance, 4),
            "avg_hybrid_score": round(metrics.avg_hybrid_score, 4),
            "max_overlap_ratio": round(metrics.max_overlap_ratio, 4),
            "duplicate_rate": round(metrics.duplicate_rate, 4),
            "unique_files": metrics.unique_files,
            "unique_chunks": metrics.unique_chunks,
            "chunk_spread": round(metrics.chunk_spread, 4),
            "rerank_improvement": round(metrics.rerank_improvement, 4),
            "rerank_changes": metrics.rerank_changes,
            "chunk_metrics": [asdict(m) for m in metrics.chunk_metrics],
        }
        
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)


class RetrievalBenchmark:
    """Benchmarks retrieval quality across multiple queries."""
    
    def __init__(self, db_path: Path, embed_model: str | None = None) -> None:
        self.db_path = db_path
        self.analyzer = RetrievalQualityAnalyzer(db_path, embed_model)
        self.results: list[RetrievalMetrics] = []
    
    def run_benchmark(
        self,
        queries: list[str],
        query_service: Any,
        limit: int = 10,
        include_overlap: bool = True,
    ) -> None:
        """Run benchmark across multiple queries."""
        for query in queries:
            results = query_service.search(query, limit=limit)
            result_dicts = [
                {
                    "chunk_id": r.chunk_id,
                    "file_id": r.file_id,
                    "filename": r.filename,
                    "char_length": r.char_length,
                    "text": r.text,
                    "score": r.score,
                    "embedding_model": r.embedding_model,
                    "embedding_dims": r.embedding_dims,
                    "is_duplicate": r.is_duplicate,
                    "embedding": None,  # Optional: add if available
                }
                for r in results
            ]
            metrics = self.analyzer.analyze_retrieval(query, result_dicts, include_overlap=include_overlap)
            self.results.append(metrics)
    
    def get_summary(self) -> dict[str, Any]:
        """Get benchmark summary statistics."""
        if not self.results:
            return {}
        
        return {
            "total_queries": len(self.results),
            "avg_results_per_query": sum(r.num_results for r in self.results) / len(self.results),
            "avg_avg_relevance": sum(r.avg_relevance for r in self.results) / len(self.results),
            "avg_hybrid_score": sum(r.avg_hybrid_score for r in self.results) / len(self.results),
            "max_overlap_overall": max((r.max_overlap_ratio for r in self.results), default=0.0),
            "avg_duplicate_rate": sum(r.duplicate_rate for r in self.results) / len(self.results),
            "queries": [
                {
                    "query": r.query,
                    "num_results": r.num_results,
                    "avg_hybrid_score": round(r.avg_hybrid_score, 4),
                    "duplicate_rate": round(r.duplicate_rate, 4),
                }
                for r in self.results
            ],
        }
    
    def close(self) -> None:
        self.analyzer.close()
