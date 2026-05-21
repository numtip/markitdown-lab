#!/usr/bin/env python3
"""
Retrieval Explainability Enhancement

Advanced explainability features:
- Semantic contribution tracking
- Keyword contribution analysis
- Chunk provenance graph
- Retrieval trace export
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class SemanticContribution:
    """Semantic contribution to retrieval score."""
    embedding_dimension: int
    activation_strength: float  # 0-1
    key_concepts: list[str]
    semantic_alignment: float
    contributing_terms: list[str]


@dataclass
class KeywordContribution:
    """Keyword contribution to retrieval score."""
    term: str
    frequency: int
    positions: list[int]
    field: str  # "title", "content", "metadata"
    field_weight: float
    bm25_component: float


@dataclass
class ProvenanceNode:
    """Node in retrieval provenance graph."""
    chunk_id: int
    filename: str
    content_hash: str
    is_original: bool
    derived_from: list[int] | None  # If from duplication detection
    ingestion_timestamp: str
    quality_score: float


@dataclass
class RetrievalTrace:
    """Complete trace of a retrieval event."""
    trace_id: str
    timestamp: str
    query: str
    query_terms: list[str]
    query_embedding: list[float]  # First 10 dims for preview
    
    # Retrieval phases
    keyword_phase: dict[str, Any]
    semantic_phase: dict[str, Any]
    fusion_phase: dict[str, Any]
    
    # Results
    top_results: list[dict]
    retrieval_time_ms: float


class SemanticExplainer:
    """Explains semantic contribution to scoring."""
    
    def explain_semantic_match(
        self,
        query_embedding: list[float],
        chunk_embedding: list[float],
        chunk_text: str,
    ) -> SemanticContribution:
        """Explain semantic match."""
        
        # Calculate dimension-wise contribution
        if len(query_embedding) > 0 and len(chunk_embedding) > 0:
            # Find top contributing dimensions
            contributions = []
            for i, (q_val, c_val) in enumerate(zip(query_embedding[:10], chunk_embedding[:10])):
                contribution = abs(q_val * c_val)
                contributions.append((i, contribution))
            
            contributions.sort(key=lambda x: x[1], reverse=True)
            top_dims = [c[0] for c in contributions[:3]]
            
            avg_strength = sum(c[1] for c in contributions) / len(contributions) if contributions else 0
        else:
            top_dims = []
            avg_strength = 0
        
        # Extract key concepts from chunk
        key_concepts = self._extract_key_concepts(chunk_text)
        
        # Calculate alignment
        alignment = self._calculate_semantic_alignment(query_embedding, chunk_embedding)
        
        return SemanticContribution(
            embedding_dimension=len(query_embedding),
            activation_strength=avg_strength,
            key_concepts=key_concepts[:5],
            semantic_alignment=alignment,
            contributing_terms=self._extract_contributing_terms(chunk_text),
        )
    
    def _extract_key_concepts(self, text: str) -> list[str]:
        """Extract key concepts from text."""
        
        # Simple extraction: longer words, not stopwords
        stopwords = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to"}
        words = text.split()
        
        concepts = [
            w for w in words
            if len(w) > 4 and w.lower() not in stopwords
        ]
        
        return concepts[:10]
    
    def _calculate_semantic_alignment(
        self,
        query_emb: list[float],
        chunk_emb: list[float],
    ) -> float:
        """Calculate semantic alignment score."""
        
        if not query_emb or not chunk_emb:
            return 0.0
        
        # Cosine similarity approximation
        dot_product = sum(q * c for q, c in zip(query_emb, chunk_emb))
        
        mag_q = sum(q ** 2 for q in query_emb) ** 0.5
        mag_c = sum(c ** 2 for c in chunk_emb) ** 0.5
        
        if mag_q == 0 or mag_c == 0:
            return 0.0
        
        similarity = dot_product / (mag_q * mag_c)
        
        return max(0.0, min(1.0, (similarity + 1) / 2))  # Normalize to 0-1
    
    def _extract_contributing_terms(self, text: str) -> list[str]:
        """Extract terms that contribute to semantic match."""
        
        # High-value terms for semantic meaning
        important_words = [
            w for w in text.split()
            if len(w) > 5 and not w.startswith('the')
        ]
        
        return important_words[:5]


class KeywordExplainer:
    """Explains keyword contribution to scoring."""
    
    def explain_keyword_matches(
        self,
        query_terms: list[str],
        chunk_text: str,
        title: str = "",
    ) -> list[KeywordContribution]:
        """Explain keyword matches."""
        
        contributions = []
        content_weight = 1.0
        title_weight = 1.5
        
        for term in query_terms:
            # Count in content
            content_count = chunk_text.lower().count(term.lower())
            title_count = title.lower().count(term.lower()) if title else 0
            
            # Find positions
            positions = []
            for i, word in enumerate(chunk_text.lower().split()):
                if term.lower() in word:
                    positions.append(i)
            
            # Determine field
            field = "title" if title_count > 0 else "content"
            field_weight_val = title_weight if field == "title" else content_weight
            
            # BM25-like component
            total_count = content_count + (title_count * 2)
            bm25_component = min(1.0, total_count / 10.0)  # Normalize
            
            contributions.append(KeywordContribution(
                term=term,
                frequency=total_count,
                positions=positions[:5],  # First 5 positions
                field=field,
                field_weight=field_weight_val,
                bm25_component=bm25_component * field_weight_val,
            ))
        
        return sorted(contributions, key=lambda x: x.bm25_component, reverse=True)


class ProvenanceGraphBuilder:
    """Builds and visualizes chunk provenance graph."""
    
    def __init__(self) -> None:
        self.nodes: dict[int, ProvenanceNode] = {}
        self.edges: list[tuple[int, int]] = []  # (from, to)
    
    def add_node(
        self,
        chunk_id: int,
        filename: str,
        content_hash: str,
        is_original: bool = True,
        derived_from: list[int] | None = None,
        ingestion_timestamp: str = "",
        quality_score: float = 0.0,
    ) -> None:
        """Add node to provenance graph."""
        
        self.nodes[chunk_id] = ProvenanceNode(
            chunk_id=chunk_id,
            filename=filename,
            content_hash=content_hash,
            is_original=is_original,
            derived_from=derived_from,
            ingestion_timestamp=ingestion_timestamp or datetime.now().isoformat(),
            quality_score=quality_score,
        )
    
    def add_derivation(self, source_chunk_id: int, derived_chunk_id: int) -> None:
        """Add edge showing derivation relationship."""
        
        self.edges.append((source_chunk_id, derived_chunk_id))
    
    def build_result_provenance(
        self,
        result_chunk_id: int,
    ) -> dict:
        """Build complete provenance for retrieval result."""
        
        if result_chunk_id not in self.nodes:
            return {"error": "Chunk not in graph"}
        
        # Trace back to original
        original_path = self._trace_to_original(result_chunk_id)
        
        # Find related chunks
        related = self._find_related_chunks(result_chunk_id)
        
        node = self.nodes[result_chunk_id]
        
        return {
            "chunk_id": result_chunk_id,
            "filename": node.filename,
            "is_original": node.is_original,
            "quality_score": node.quality_score,
            "original_source": original_path,
            "related_chunks": related,
            "ingestion_timestamp": node.ingestion_timestamp,
        }
    
    def _trace_to_original(self, chunk_id: int) -> list[int]:
        """Trace chunk back to original source."""
        
        path = [chunk_id]
        current = chunk_id
        
        while current in self.nodes:
            node = self.nodes[current]
            if node.derived_from:
                current = node.derived_from[0]
                path.append(current)
            else:
                break
        
        return path
    
    def _find_related_chunks(self, chunk_id: int) -> list[int]:
        """Find chunks related to this one."""
        
        related = set()
        
        # Find chunks derived from this one
        for from_id, to_id in self.edges:
            if from_id == chunk_id:
                related.add(to_id)
            elif to_id == chunk_id:
                related.add(from_id)
        
        return list(related)
    
    def export_graph(self, output_path: Path) -> None:
        """Export provenance graph as JSON."""
        
        graph_data = {
            "nodes": [asdict(node) for node in self.nodes.values()],
            "edges": [{"source": s, "target": t} for s, t in self.edges],
            "exported_at": datetime.now().isoformat(),
        }
        
        output_path.write_text(json.dumps(graph_data, indent=2))


class RetrievalTraceCollector:
    """Collects and exports retrieval traces."""
    
    def __init__(self) -> None:
        self.traces: list[RetrievalTrace] = []
    
    def record_retrieval(
        self,
        trace_id: str,
        query: str,
        query_terms: list[str],
        query_embedding: list[float],
        keyword_phase: dict,
        semantic_phase: dict,
        fusion_phase: dict,
        top_results: list[dict],
        retrieval_time_ms: float,
    ) -> None:
        """Record retrieval trace."""
        
        trace = RetrievalTrace(
            trace_id=trace_id,
            timestamp=datetime.now().isoformat(),
            query=query,
            query_terms=query_terms,
            query_embedding=query_embedding[:10],  # Store first 10 dims
            keyword_phase=keyword_phase,
            semantic_phase=semantic_phase,
            fusion_phase=fusion_phase,
            top_results=top_results,
            retrieval_time_ms=retrieval_time_ms,
        )
        
        self.traces.append(trace)
    
    def export_traces(self, output_path: Path, limit: int | None = None) -> None:
        """Export retrieval traces."""
        
        traces_to_export = self.traces[-limit:] if limit else self.traces
        
        traces_data = [asdict(trace) for trace in traces_to_export]
        
        output_path.write_text(json.dumps(traces_data, indent=2))
    
    def get_trace_summary(self) -> dict:
        """Get summary of collected traces."""
        
        if not self.traces:
            return {"total_traces": 0}
        
        retrieval_times = [t.retrieval_time_ms for t in self.traces]
        
        return {
            "total_traces": len(self.traces),
            "avg_retrieval_time_ms": sum(retrieval_times) / len(retrieval_times),
            "min_retrieval_time_ms": min(retrieval_times),
            "max_retrieval_time_ms": max(retrieval_times),
            "date_range": {
                "first": self.traces[0].timestamp if self.traces else None,
                "last": self.traces[-1].timestamp if self.traces else None,
            },
        }


class AdvancedRetrieverExplainer:
    """Master explainability engine."""
    
    def __init__(self) -> None:
        self.semantic_explainer = SemanticExplainer()
        self.keyword_explainer = KeywordExplainer()
        self.provenance_builder = ProvenanceGraphBuilder()
        self.trace_collector = RetrievalTraceCollector()
    
    def explain_result(
        self,
        chunk_id: int,
        filename: str,
        chunk_text: str,
        title: str,
        query: str,
        query_terms: list[str],
        query_embedding: list[float],
        chunk_embedding: list[float],
        bm25_score: float,
        semantic_score: float,
        final_score: float,
    ) -> dict:
        """Generate comprehensive explanation for result."""
        
        # Semantic explanation
        semantic_explain = self.semantic_explainer.explain_semantic_match(
            query_embedding, chunk_embedding, chunk_text
        )
        
        # Keyword explanation
        keyword_explains = self.keyword_explainer.explain_keyword_matches(
            query_terms, chunk_text, title
        )
        
        # Score breakdown
        score_breakdown = {
            "keyword_score": bm25_score,
            "keyword_weight": 0.40,
            "keyword_contribution": bm25_score * 0.40,
            "semantic_score": semantic_score,
            "semantic_weight": 0.60,
            "semantic_contribution": semantic_score * 0.60,
            "final_score": final_score,
        }
        
        return {
            "chunk_id": chunk_id,
            "filename": filename,
            "query": query,
            "timestamp": datetime.now().isoformat(),
            "score_breakdown": score_breakdown,
            "semantic_explanation": asdict(semantic_explain),
            "keyword_matches": [asdict(kw) for kw in keyword_explains],
            "provenance": self.provenance_builder.build_result_provenance(chunk_id),
        }
    
    def generate_retrieval_audit_report(
        self,
        output_path: Path,
        query: str,
        results: list[dict],
    ) -> None:
        """Generate comprehensive retrieval audit report."""
        
        report = [
            "# Retrieval Explainability Report",
            "",
            f"Query: {query}",
            f"Generated: {datetime.now().isoformat()}",
            "",
            "## Results Explained",
        ]
        
        for i, result in enumerate(results[:10], 1):
            report.append(f"\n### Rank {i}: {result.get('filename', 'Unknown')}")
            report.append(f"- Score: {result.get('final_score', 0):.3f}")
            
            if "score_breakdown" in result:
                breakdown = result["score_breakdown"]
                report.append(f"- Keyword (40%): {breakdown.get('keyword_score', 0):.3f}")
                report.append(f"- Semantic (60%): {breakdown.get('semantic_score', 0):.3f}")
            
            if "keyword_matches" in result:
                keywords = result["keyword_matches"]
                if keywords:
                    report.append(f"- Key terms: {', '.join(kw['term'] for kw in keywords[:3])}")
        
        output_path.write_text("\n".join(report))
