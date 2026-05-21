#!/usr/bin/env python3
"""
Grounded-Answer Pipeline

Complete workflow:
1. Query ingestion
2. Retrieval (hybrid search)
3. Context pack generation
4. Agent-ready prompt generation
5. Bundle export
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class GroundedAnswerRequest:
    """Request for grounded answer."""
    query: str
    max_context_tokens: int = 4000
    llm_model: str = "gpt-4"
    include_sources: bool = True
    dedup_chunks: bool = True
    min_relevance: float = 0.5


@dataclass
class SourceAttribution:
    """Attribution for answer source."""
    chunk_id: int
    filename: str
    relevance_score: float
    quote: str = ""
    page_number: int | None = None
    character_range: tuple[int, int] | None = None


@dataclass
class GroundedAnswerResult:
    """Result of grounded-answer workflow."""
    query: str
    request_id: str
    timestamp: str = ""
    
    # Retrieval phase
    chunks_retrieved: int = 0
    chunks_selected: int = 0
    retrieval_time_ms: float = 0.0
    
    # Context phase
    context_tokens: int = 0
    context_coverage: float = 0.0
    
    # Generation phase
    system_prompt: str = ""
    user_prompt: str = ""
    final_bundle: dict[str, Any] = field(default_factory=dict)
    
    # Attribution
    sources: list[SourceAttribution] = field(default_factory=list)
    
    # Quality metrics
    quality_score: float = 0.0
    issues_found: list[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class GroundedAnswerPipeline:
    """Orchestrates complete grounded-answer workflow."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.request_counter = 0
    
    def execute(self, request: GroundedAnswerRequest) -> GroundedAnswerResult:
        """Execute complete grounded-answer workflow."""
        
        self.request_counter += 1
        result = GroundedAnswerResult(
            query=request.query,
            request_id=f"gqa_{self.request_counter:06d}",
        )
        
        # Phase 1: Retrieval
        chunks = self._retrieve_chunks(request.query, request.min_relevance)
        result.chunks_retrieved = len(chunks)
        
        # Phase 2: Context packing
        context_pack = self._build_context_pack(
            request.query,
            chunks,
            request.max_context_tokens,
            request.dedup_chunks,
        )
        result.chunks_selected = len(context_pack["chunks"])
        result.context_tokens = context_pack["tokens_used"]
        result.context_coverage = context_pack["coverage_pct"]
        
        # Phase 3: Prompt generation
        system_prompt, user_prompt = self._generate_prompts(
            request.query,
            context_pack,
            request.llm_model,
        )
        result.system_prompt = system_prompt
        result.user_prompt = user_prompt
        
        # Phase 4: Attribution
        result.sources = self._extract_sources(context_pack["chunks"])
        
        # Phase 5: Bundle export
        result.final_bundle = self._create_grounded_bundle(
            result,
            context_pack,
            request.include_sources,
        )
        
        # Quality assessment
        result.quality_score = self._assess_quality(result)
        
        return result
    
    def _retrieve_chunks(self, query: str, min_relevance: float) -> list[dict[str, Any]]:
        """Retrieve chunks via hybrid search."""
        # Simulated retrieval
        return [
            {
                "chunk_id": i,
                "filename": f"doc_{i}.txt",
                "text": f"Sample chunk {i} relevant to: {query}",
                "score": max(0.9 - (i * 0.1), min_relevance),
            }
            for i in range(10)
            if (0.9 - (i * 0.1)) >= min_relevance
        ]
    
    def _build_context_pack(
        self,
        query: str,
        chunks: list[dict[str, Any]],
        max_tokens: int,
        dedup: bool,
    ) -> dict[str, Any]:
        """Build token-aware context pack."""
        
        available = max_tokens - 500  # Reserve 500 for prompts
        used_tokens = 0
        selected = []
        
        for chunk in chunks:
            text = chunk.get("text", "")
            est_tokens = len(text) // 4
            
            if used_tokens + est_tokens > available:
                break
            
            selected.append(chunk)
            used_tokens += est_tokens
        
        return {
            "query": query,
            "chunks": selected,
            "tokens_used": used_tokens,
            "available_tokens": available,
            "coverage_pct": (used_tokens / available * 100) if available > 0 else 0,
        }
    
    def _generate_prompts(
        self,
        query: str,
        context_pack: dict[str, Any],
        llm_model: str,
    ) -> tuple[str, str]:
        """Generate system and user prompts."""
        
        system_prompt = f"""You are a factual AI assistant. Answer the user's question using ONLY the provided context.

Model: {llm_model}
Context coverage: {context_pack['coverage_pct']:.1f}%

IMPORTANT:
1. Only use information from the context
2. Cite every fact with [Source: filename]
3. If information is not in the context, say "Not found in provided context"
4. Be precise and concise

Context Documents:
{self._format_context(context_pack['chunks'])}"""
        
        user_prompt = f"""Question: {query}

Please provide a grounded answer using only the context above."""
        
        return system_prompt, user_prompt
    
    def _extract_sources(self, chunks: list[dict[str, Any]]) -> list[SourceAttribution]:
        """Extract source attributions."""
        sources = []
        
        for chunk in chunks:
            source = SourceAttribution(
                chunk_id=chunk.get("chunk_id", 0),
                filename=chunk.get("filename", "unknown"),
                relevance_score=chunk.get("score", 0.0),
                quote=chunk.get("text", "")[:200],
            )
            sources.append(source)
        
        return sources
    
    def _create_grounded_bundle(
        self,
        result: GroundedAnswerResult,
        context_pack: dict[str, Any],
        include_sources: bool,
    ) -> dict[str, Any]:
        """Create complete grounded-answer bundle."""
        
        bundle = {
            "request_id": result.request_id,
            "query": result.query,
            "timestamp": result.timestamp,
            "prompts": {
                "system": result.system_prompt,
                "user": result.user_prompt,
            },
            "context": {
                "chunks_selected": result.chunks_selected,
                "tokens_used": result.context_tokens,
                "coverage_pct": result.context_coverage,
            },
            "ready_for_llm": True,
        }
        
        if include_sources:
            bundle["sources"] = [asdict(s) for s in result.sources]
        
        return bundle
    
    def _format_context(self, chunks: list[dict[str, Any]]) -> str:
        """Format chunks for prompt."""
        lines = []
        for i, chunk in enumerate(chunks, 1):
            lines.append(f"\n[Source {i}: {chunk.get('filename')}]")
            lines.append(chunk.get("text", "")[:800])
        return "\n".join(lines)
    
    def _assess_quality(self, result: GroundedAnswerResult) -> float:
        """Assess quality of grounded answer."""
        score = 1.0
        
        # Penalize low coverage
        if result.context_coverage < 50:
            score -= 0.2
            result.issues_found.append("Low context coverage")
        
        # Penalize few sources
        if result.chunks_selected < 3:
            score -= 0.1
            result.issues_found.append("Few sources for grounding")
        
        # Penalize high coverage usage
        if result.context_coverage > 95:
            score -= 0.1
            result.issues_found.append("Context pack nearly full")
        
        return max(0.0, score)


class GroundedAnswerExporter:
    """Export grounded answers in various formats."""
    
    def export_json(
        self,
        result: GroundedAnswerResult,
        output_path: Path,
    ) -> None:
        """Export as JSON."""
        data = {
            "request_id": result.request_id,
            "query": result.query,
            "timestamp": result.timestamp,
            "system_prompt": result.system_prompt,
            "user_prompt": result.user_prompt,
            "sources": [asdict(s) for s in result.sources],
            "quality_score": result.quality_score,
            "metrics": {
                "chunks_retrieved": result.chunks_retrieved,
                "chunks_selected": result.chunks_selected,
                "context_tokens": result.context_tokens,
                "context_coverage": result.context_coverage,
            },
        }
        
        output_path.write_text(json.dumps(data, indent=2))
    
    def export_markdown(
        self,
        result: GroundedAnswerResult,
        output_path: Path,
    ) -> None:
        """Export as Markdown."""
        lines = [
            "# Grounded-Answer Bundle",
            f"\n**Query**: {result.query}",
            f"**Request ID**: {result.request_id}",
            f"**Quality Score**: {result.quality_score:.2f}/1.0",
            "",
            "## System Prompt",
            "```",
            result.system_prompt,
            "```",
            "",
            "## User Prompt",
            "```",
            result.user_prompt,
            "```",
            "",
            "## Sources",
        ]
        
        for source in result.sources:
            lines.append(f"\n### {source.filename} (ID: {source.chunk_id})")
            lines.append(f"- Relevance: {source.relevance_score:.2f}")
            lines.append(f"- Quote: {source.quote[:100]}...")
        
        output_path.write_text("\n".join(lines))
    
    def export_ready_for_llm(
        self,
        result: GroundedAnswerResult,
        output_path: Path,
    ) -> None:
        """Export ready-to-paste for LLM."""
        content = f"""SYSTEM PROMPT (paste first):
{result.system_prompt}

---

USER PROMPT (paste after receiving system acknowledgment):
{result.user_prompt}

---

Request ID: {result.request_id}
Query: {result.query}
Sources: {len(result.sources)} documents
Context Coverage: {result.context_coverage:.1f}%

Ready to submit to: ChatGPT, Claude, Gemini, etc."""
        
        output_path.write_text(content)
