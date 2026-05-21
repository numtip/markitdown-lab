#!/usr/bin/env python3
"""
Hybrid Retrieval Module

Combines:
- SQLite FTS for keyword search
- Embedding-based semantic search
- Reranking and diversification
"""

from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ingest_pipeline import HashEmbeddingBackend, SentenceTransformerBackend


@dataclass
class HybridResult:
    """Single result from hybrid search."""
    chunk_id: int
    file_id: int
    filename: str
    relative_path: str
    text: str
    char_length: int
    
    # Scores
    bm25_score: float
    semantic_score: float
    hybrid_score: float
    
    # Metadata
    embedding_model: str
    embedding_dims: int
    source_path: str
    status: str
    is_duplicate: bool


class HybridRetriever:
    """Hybrid retrieval combining keyword and semantic search."""
    
    def __init__(self, db_path: Path, embed_model: str | None = None) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.embed_model = embed_model
        self.embedding_backend = self._resolve_backend()
        self._create_fts_index()
    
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
    
    def _create_fts_index(self) -> None:
        """Create or verify FTS virtual table for keyword search."""
        try:
            self.conn.execute("SELECT 1 FROM chunks_fts LIMIT 1")
        except sqlite3.OperationalError:
            # Create FTS5 index
            try:
                self.conn.execute("""
                    CREATE VIRTUAL TABLE chunks_fts USING fts5(
                        chunk_id UNINDEXED,
                        file_id UNINDEXED,
                        text,
                        filename
                    )
                """)
                
                # Populate FTS table from chunks
                cur = self.conn.execute(
                    "SELECT c.id as chunk_id, c.file_id, c.text, f.filename FROM chunks c JOIN files f ON c.file_id = f.id"
                )
                rows = cur.fetchall()
                for row in rows:
                    self.conn.execute(
                        "INSERT INTO chunks_fts (chunk_id, file_id, text, filename) VALUES (?, ?, ?, ?)",
                        (row["chunk_id"], row["file_id"], row["text"], row["filename"])
                    )
                self.conn.commit()
            except sqlite3.OperationalError:
                pass  # Index may already exist
    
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
    
    def _vector_from_blob(self, blob: bytes, dims: int) -> list[float]:
        """Deserialize vector from blob storage."""
        try:
            import struct
            format_str = f"{dims}f"
            return list(struct.unpack(format_str, blob))
        except Exception:
            return []
    
    def keyword_search(
        self,
        query: str,
        limit: int = 20,
        exclude_duplicates: bool = True,
    ) -> list[dict[str, Any]]:
        """Full-text search using SQLite FTS5."""
        
        # Prepare FTS query
        fts_query = " AND ".join(f'"{term}"' for term in query.split())
        
        try:
            sql = """
                SELECT DISTINCT
                    c.id as chunk_id,
                    c.file_id,
                    f.filename,
                    f.relative_path,
                    c.text,
                    c.char_length,
                    f.source_path,
                    f.status,
                    f.is_duplicate,
                    chunks_fts.rank
                FROM chunks_fts
                JOIN chunks c ON chunks_fts.chunk_id = c.id
                JOIN files f ON c.file_id = f.id
                WHERE chunks_fts MATCH ?
            """
            if exclude_duplicates:
                sql += " AND f.is_duplicate = 0"
            
            sql += " ORDER BY chunks_fts.rank ASC LIMIT ?"
            
            cur = self.conn.execute(sql, (fts_query, limit))
            rows = cur.fetchall()
            
            results = []
            for row in rows:
                results.append({
                    "chunk_id": row["chunk_id"],
                    "file_id": row["file_id"],
                    "filename": row["filename"],
                    "relative_path": row["relative_path"],
                    "text": row["text"],
                    "char_length": row["char_length"],
                    "source_path": row["source_path"],
                    "status": row["status"],
                    "is_duplicate": bool(row["is_duplicate"]),
                    "bm25_score": -row["rank"] if row["rank"] else 0.0,  # FTS rank is negative
                })
            
            return results
        except sqlite3.OperationalError:
            return []
    
    def semantic_search(
        self,
        query: str,
        limit: int = 20,
        exclude_duplicates: bool = True,
    ) -> list[dict[str, Any]]:
        """Vector similarity search."""
        
        query_embedding = self._embed_text(query)
        if not query_embedding:
            return []
        
        # Get all chunks with embeddings
        sql = """
            SELECT
                c.id as chunk_id,
                c.file_id,
                f.filename,
                f.relative_path,
                c.text,
                c.char_length,
                f.source_path,
                f.status,
                f.is_duplicate,
                e.vector_blob,
                e.dims,
                e.model_name
            FROM chunks c
            JOIN files f ON c.file_id = f.id
            LEFT JOIN embeddings e ON c.id = e.chunk_id
            WHERE e.vector_blob IS NOT NULL
        """
        if exclude_duplicates:
            sql += " AND f.is_duplicate = 0"
        
        cur = self.conn.execute(sql)
        rows = cur.fetchall()
        
        # Score all results
        scored_results = []
        for row in rows:
            embedding = self._vector_from_blob(row["vector_blob"], row["dims"])
            score = self._cosine_similarity(query_embedding, embedding)
            
            scored_results.append({
                "chunk_id": row["chunk_id"],
                "file_id": row["file_id"],
                "filename": row["filename"],
                "relative_path": row["relative_path"],
                "text": row["text"],
                "char_length": row["char_length"],
                "source_path": row["source_path"],
                "status": row["status"],
                "is_duplicate": bool(row["is_duplicate"]),
                "semantic_score": score,
                "embedding_model": row["model_name"],
                "embedding_dims": row["dims"],
            })
        
        # Sort by score and limit
        scored_results.sort(key=lambda x: x["semantic_score"], reverse=True)
        return scored_results[:limit]
    
    def hybrid_search(
        self,
        query: str,
        limit: int = 20,
        keyword_weight: float = 0.4,
        semantic_weight: float = 0.6,
        exclude_duplicates: bool = True,
        rerank: bool = True,
    ) -> list[HybridResult]:
        """Hybrid search combining keyword and semantic results."""
        
        # Get both result sets
        keyword_results = self.keyword_search(query, limit=limit * 2, exclude_duplicates=exclude_duplicates)
        semantic_results = self.semantic_search(query, limit=limit * 2, exclude_duplicates=exclude_duplicates)
        
        # Merge results by chunk_id
        merged: dict[int, dict[str, Any]] = {}
        
        # Add keyword results
        for i, result in enumerate(keyword_results):
            chunk_id = result["chunk_id"]
            # Normalize BM25 score (FTS rank is negative, lower is better)
            norm_bm25 = max(0.0, 1.0 + result["bm25_score"]) / (len(keyword_results) + 1)
            result["bm25_score"] = norm_bm25
            merged[chunk_id] = result
            merged[chunk_id]["semantic_score"] = 0.0
        
        # Add semantic results (merge with existing)
        for i, result in enumerate(semantic_results):
            chunk_id = result["chunk_id"]
            if chunk_id in merged:
                merged[chunk_id]["semantic_score"] = result["semantic_score"]
            else:
                merged[chunk_id] = result
                merged[chunk_id]["bm25_score"] = 0.0
        
        # Compute hybrid scores
        for chunk_id, result in merged.items():
            bm25 = result.get("bm25_score", 0.0)
            semantic = result.get("semantic_score", 0.0)
            hybrid = keyword_weight * bm25 + semantic_weight * semantic
            result["hybrid_score"] = hybrid
        
        # Sort by hybrid score
        sorted_results = sorted(merged.values(), key=lambda x: x["hybrid_score"], reverse=True)[:limit]
        
        # Rerank if enabled
        if rerank:
            sorted_results = self._rerank_results(sorted_results, query)
        
        # Convert to HybridResult objects
        return [
            HybridResult(
                chunk_id=r["chunk_id"],
                file_id=r["file_id"],
                filename=r["filename"],
                relative_path=r["relative_path"],
                text=r["text"],
                char_length=r["char_length"],
                bm25_score=r.get("bm25_score", 0.0),
                semantic_score=r.get("semantic_score", 0.0),
                hybrid_score=r["hybrid_score"],
                embedding_model=r.get("embedding_model", "unknown"),
                embedding_dims=r.get("embedding_dims", 0),
                source_path=r["source_path"],
                status=r["status"],
                is_duplicate=r["is_duplicate"],
            )
            for r in sorted_results
        ]
    
    def _rerank_results(
        self,
        results: list[dict[str, Any]],
        query: str,
        window_size: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Rerank top results using query-specific relevance.
        Only reranks top N results to maintain performance.
        """
        if len(results) <= 1:
            return results
        
        # Only rerank top window
        top_results = results[:window_size]
        rest = results[window_size:]
        
        # Score rerank based on query term coverage and text coherence
        rerank_scores = []
        query_terms = set(query.lower().split())
        
        for result in top_results:
            text_lower = result["text"].lower()
            
            # Term coverage score
            term_coverage = sum(1 for term in query_terms if term in text_lower) / len(query_terms) if query_terms else 0.0
            
            # Penalize very short or very long chunks slightly
            length_score = min(1.0, result["char_length"] / 200.0) if result["char_length"] > 0 else 0.5
            
            # Combine into rerank score
            rerank = 0.6 * term_coverage + 0.4 * length_score
            rerank_scores.append((result, rerank))
        
        # Sort by rerank score
        rerank_scores.sort(key=lambda x: x[1], reverse=True)
        reranked = [r[0] for r in rerank_scores]
        
        return reranked + rest
