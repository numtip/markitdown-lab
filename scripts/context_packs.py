#!/usr/bin/env python3
"""
Context-Pack Generation Module

Exports relevant chunks as:
- Token-aware bundles
- GPT/Codex-ready context files
- Structured JSON/Markdown exports
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import tiktoken


@dataclass
class TokenBudget:
    """Token budget configuration."""
    total_tokens: int = 4000  # e.g., for GPT-3.5 API calls
    reserve_for_prompt: int = 500  # Reserved for user query
    reserve_for_response: int = 500  # Reserved for model response
    
    @property
    def available_for_context(self) -> int:
        return self.total_tokens - self.reserve_for_prompt - self.reserve_for_response


@dataclass
class ContextChunk:
    """Single chunk in a context pack."""
    chunk_id: int
    file_id: int
    filename: str
    relative_path: str
    source_path: str
    text: str
    section_number: int
    
    # Metadata
    relevance_score: float = 0.0
    file_position: str = "middle"  # "start" | "middle" | "end"
    char_length: int = 0
    token_count: int = 0


@dataclass
class ContextPack:
    """Structured context pack for LLM consumption."""
    query: str
    created_at: str
    budget: TokenBudget
    
    chunks: list[ContextChunk] = field(default_factory=list)
    total_tokens: int = 0
    coverage_pct: float = 0.0  # % of available budget used
    
    metadata: dict[str, Any] = field(default_factory=dict)


class ContextPackGenerator:
    """Generates token-aware context packs from retrieved chunks."""
    
    def __init__(self, encoding_name: str = "cl100k_base") -> None:
        """Initialize token counter (defaults to GPT-3.5/4 encoding)."""
        try:
            self.encoding = tiktoken.get_encoding(encoding_name)
        except Exception:
            # Fallback: simple estimation
            self.encoding = None
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.encoding:
            return len(self.encoding.encode(text))
        else:
            # Fallback: rough estimate (1 token ~= 4 chars)
            return max(1, len(text) // 4)
    
    def _estimate_file_position(self, chunk_index: int, total_chunks: int) -> str:
        """Estimate chunk position in file."""
        if total_chunks == 0:
            return "middle"
        ratio = chunk_index / total_chunks
        if ratio < 0.2:
            return "start"
        elif ratio > 0.8:
            return "end"
        else:
            return "middle"
    
    def generate_pack(
        self,
        query: str,
        results: list[dict[str, Any]],
        budget: TokenBudget | None = None,
        include_metadata: bool = True,
        deduplicate: bool = True,
    ) -> ContextPack:
        """Generate context pack from retrieval results."""
        
        if budget is None:
            budget = TokenBudget()
        
        pack = ContextPack(
            query=query,
            created_at=self._get_timestamp(),
            budget=budget,
        )
        
        # Deduplicate if needed
        if deduplicate:
            seen_chunks = set()
            unique_results = []
            for r in results:
                chunk_id = r.get("chunk_id")
                if chunk_id not in seen_chunks:
                    seen_chunks.add(chunk_id)
                    unique_results.append(r)
            results = unique_results
        
        # Add chunks while respecting token budget
        used_tokens = 0
        available = budget.available_for_context
        
        for section_num, result in enumerate(results, 1):
            text = result.get("text", "")
            tokens = self._count_tokens(text)
            
            # Check if adding this chunk would exceed budget
            if used_tokens + tokens > available:
                # Try to fit partial chunks if enabled
                break
            
            chunk = ContextChunk(
                chunk_id=result.get("chunk_id", 0),
                file_id=result.get("file_id", 0),
                filename=result.get("filename", "unknown"),
                relative_path=result.get("relative_path", ""),
                source_path=result.get("source_path", ""),
                text=text,
                section_number=section_num,
                relevance_score=result.get("score", result.get("hybrid_score", 0.0)),
                char_length=len(text),
                token_count=tokens,
                file_position=result.get("file_position", "middle"),
            )
            
            pack.chunks.append(chunk)
            used_tokens += tokens
        
        pack.total_tokens = used_tokens
        pack.coverage_pct = (used_tokens / available * 100) if available > 0 else 0.0
        
        if include_metadata:
            pack.metadata = {
                "total_chunks_retrieved": len(results),
                "chunks_included": len(pack.chunks),
                "avg_relevance_score": sum(c.relevance_score for c in pack.chunks) / len(pack.chunks) if pack.chunks else 0.0,
                "file_diversity": len(set(c.file_id for c in pack.chunks)),
            }
        
        return pack
    
    def export_as_markdown(
        self,
        pack: ContextPack,
        output_path: Path,
        include_frontmatter: bool = True,
    ) -> None:
        """Export context pack as Markdown file."""
        
        lines = []
        
        if include_frontmatter:
            lines.extend([
                "---",
                f"title: Context Pack - {self._escape_yaml(pack.query)}",
                f"created: {pack.created_at}",
                f"total_tokens: {pack.total_tokens}",
                f"coverage: {pack.coverage_pct:.1f}%",
                "---",
                "",
            ])
        
        lines.extend([
            f"# Context Pack for Query: {pack.query}",
            "",
            f"**Tokens Used**: {pack.total_tokens} / {pack.budget.available_for_context}",
            f"**Coverage**: {pack.coverage_pct:.1f}%",
            f"**Chunks**: {len(pack.chunks)} sources",
            "",
        ])
        
        # File summary
        file_groups = {}
        for chunk in pack.chunks:
            fname = chunk.filename
            if fname not in file_groups:
                file_groups[fname] = []
            file_groups[fname].append(chunk)
        
        lines.append("## Source Files\n")
        for fname, chunks in file_groups.items():
            lines.append(f"- **{fname}**: {len(chunks)} chunk(s)")
        lines.append("")
        
        # Chunks
        lines.append("## Chunks\n")
        for chunk in pack.chunks:
            lines.extend([
                f"### [{chunk.section_number}] {chunk.filename}",
                f"**Relevance**: {chunk.relevance_score:.3f} | **Tokens**: {chunk.token_count} | **Position**: {chunk.file_position}",
                "",
                chunk.text,
                "",
                "---",
                "",
            ])
        
        with open(output_path, "w") as f:
            f.write("\n".join(lines))
    
    def export_as_json(
        self,
        pack: ContextPack,
        output_path: Path,
        include_full_text: bool = True,
    ) -> None:
        """Export context pack as JSON."""
        
        data = {
            "query": pack.query,
            "created_at": pack.created_at,
            "tokens": {
                "total": pack.total_tokens,
                "available_budget": pack.budget.available_for_context,
                "coverage_pct": pack.coverage_pct,
            },
            "metadata": pack.metadata,
            "chunks": [
                {
                    "section": chunk.section_number,
                    "chunk_id": chunk.chunk_id,
                    "file_id": chunk.file_id,
                    "filename": chunk.filename,
                    "relative_path": chunk.relative_path,
                    "source_path": chunk.source_path,
                    "relevance": chunk.relevance_score,
                    "tokens": chunk.token_count,
                    "char_length": chunk.char_length,
                    "file_position": chunk.file_position,
                    **({"text": chunk.text} if include_full_text else {}),
                }
                for chunk in pack.chunks
            ],
        }
        
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
    
    def export_as_jsonl(
        self,
        pack: ContextPack,
        output_path: Path,
    ) -> None:
        """Export context pack as JSONL (one chunk per line)."""
        
        with open(output_path, "w") as f:
            for chunk in pack.chunks:
                record = {
                    "query": pack.query,
                    "section": chunk.section_number,
                    "chunk_id": chunk.chunk_id,
                    "filename": chunk.filename,
                    "relevance": chunk.relevance_score,
                    "tokens": chunk.token_count,
                    "file_position": chunk.file_position,
                    "text": chunk.text,
                }
                f.write(json.dumps(record) + "\n")
    
    def export_as_bundle(
        self,
        pack: ContextPack,
        output_dir: Path,
        formats: list[str] | None = None,
    ) -> dict[str, Path]:
        """
        Export context pack in multiple formats to bundle directory.
        
        Returns: mapping of format -> output path
        """
        
        if formats is None:
            formats = ["markdown", "json", "jsonl"]
        
        output_dir.mkdir(parents=True, exist_ok=True)
        base_name = self._sanitize_filename(pack.query)[:64]
        paths = {}
        
        if "markdown" in formats:
            md_path = output_dir / f"{base_name}.md"
            self.export_as_markdown(pack, md_path)
            paths["markdown"] = md_path
        
        if "json" in formats:
            json_path = output_dir / f"{base_name}.json"
            self.export_as_json(pack, json_path)
            paths["json"] = json_path
        
        if "jsonl" in formats:
            jsonl_path = output_dir / f"{base_name}.jsonl"
            self.export_as_jsonl(pack, jsonl_path)
            paths["jsonl"] = jsonl_path
        
        # Export metadata
        meta_path = output_dir / f"{base_name}_metadata.json"
        with open(meta_path, "w") as f:
            json.dump({
                "query": pack.query,
                "total_tokens": pack.total_tokens,
                "coverage_pct": pack.coverage_pct,
                "num_chunks": len(pack.chunks),
                "formats_exported": list(paths.keys()),
            }, f, indent=2)
        paths["metadata"] = meta_path
        
        return paths
    
    def _sanitize_filename(self, text: str) -> str:
        """Convert text to safe filename."""
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"[\s]+", "_", text)
        return text.lower()
    
    def _escape_yaml(self, text: str) -> str:
        """Escape text for YAML frontmatter."""
        return text.replace('"', '\\"').replace("\n", " ")[:100]
    
    def _get_timestamp(self) -> str:
        """Get ISO timestamp."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()


class BudgetCalculator:
    """Helper to calculate token budgets for various LLM contexts."""
    
    @staticmethod
    def gpt35_api_call(max_tokens: int = 2048) -> TokenBudget:
        """Budget for GPT-3.5 API call."""
        total = min(max_tokens, 4096)
        return TokenBudget(
            total_tokens=total,
            reserve_for_prompt=300,
            reserve_for_response=500,
        )
    
    @staticmethod
    def gpt4_api_call(max_tokens: int = 4096) -> TokenBudget:
        """Budget for GPT-4 API call."""
        total = min(max_tokens, 8000)
        return TokenBudget(
            total_tokens=total,
            reserve_for_prompt=500,
            reserve_for_response=500,
        )
    
    @staticmethod
    def codex_completion(max_tokens: int = 4000) -> TokenBudget:
        """Budget for Codex completion."""
        total = min(max_tokens, 4096)
        return TokenBudget(
            total_tokens=total,
            reserve_for_prompt=400,
            reserve_for_response=800,
        )
    
    @staticmethod
    def claude_sonnet(max_tokens: int = 8000) -> TokenBudget:
        """Budget for Claude Sonnet."""
        total = min(max_tokens, 100000)
        return TokenBudget(
            total_tokens=total,
            reserve_for_prompt=1000,
            reserve_for_response=1000,
        )
