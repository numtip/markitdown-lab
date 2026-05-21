#!/usr/bin/env python3
"""
Context Injection Workflow

Workflow:
1. Retrieve chunks via hybrid search
2. Build GPT-ready context packs
3. Export agent-ready prompts
4. Generate system prompts with context
5. Format for different LLM APIs
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class ContextInjectionConfig:
    """Configuration for context injection."""
    retrieval_limit: int = 20
    keyword_weight: float = 0.4
    semantic_weight: float = 0.6
    rerank: bool = True
    deduplication: bool = True
    
    # LLM configuration
    llm_model: str = "gpt-4"  # gpt-3.5-turbo, claude-3, etc.
    max_context_tokens: int = 4000
    system_prompt_reserve: int = 500
    response_reserve: int = 500
    
    # Export formats
    include_markdown: bool = True
    include_json: bool = True
    include_prompts: bool = True


@dataclass
class ContextInjectionResult:
    """Result of context injection workflow."""
    query: str
    chunks_retrieved: int
    chunks_in_pack: int
    tokens_used: int
    coverage_percentage: float
    
    # Generated outputs
    context_pack_path: str | None = None
    system_prompt: str = ""
    user_prompt_template: str = ""
    
    formats_exported: list[str] = None
    
    def __post_init__(self):
        if self.formats_exported is None:
            self.formats_exported = []


class ContextInjectionWorkflow:
    """Manages context retrieval and injection for LLM workflows."""
    
    def __init__(
        self,
        db_path: Path,
        config: ContextInjectionConfig | None = None,
    ) -> None:
        self.db_path = db_path
        self.config = config or ContextInjectionConfig()
    
    def execute(
        self,
        query: str,
        output_dir: Path | None = None,
    ) -> ContextInjectionResult:
        """Execute full context injection workflow."""
        
        output_dir = output_dir or Path(self.db_path.parent) / "context_packs"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        result = ContextInjectionResult(
            query=query,
            chunks_retrieved=0,
            chunks_in_pack=0,
            tokens_used=0,
            coverage_percentage=0.0,
        )
        
        # Step 1: Retrieve chunks
        chunks = self._retrieve_chunks(query)
        result.chunks_retrieved = len(chunks)
        
        # Step 2: Build context pack
        context_pack = self._build_context_pack(query, chunks)
        result.chunks_in_pack = len(context_pack.get("chunks", []))
        result.tokens_used = context_pack.get("tokens_used", 0)
        result.coverage_percentage = context_pack.get("coverage_pct", 0.0)
        
        # Step 3: Generate prompts
        system_prompt, user_template = self._generate_prompts(query, context_pack)
        result.system_prompt = system_prompt
        result.user_prompt_template = user_template
        
        # Step 4: Export formats
        result.context_pack_path = str(output_dir / f"context_{self._sanitize_filename(query)}")
        result.formats_exported = self._export_formats(
            query,
            context_pack,
            system_prompt,
            user_template,
            output_dir,
        )
        
        return result
    
    def _retrieve_chunks(self, query: str) -> list[dict[str, Any]]:
        """Retrieve chunks via hybrid search."""
        # Simulated retrieval - in real implementation would use hybrid_retriever
        return [
            {
                "chunk_id": i,
                "filename": f"doc_{i}.txt",
                "text": f"Sample chunk {i} for query: {query}",
                "score": 0.9 - (i * 0.05),
            }
            for i in range(self.config.retrieval_limit)
        ]
    
    def _build_context_pack(
        self,
        query: str,
        chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build token-aware context pack."""
        
        available_tokens = (
            self.config.max_context_tokens
            - self.config.system_prompt_reserve
            - self.config.response_reserve
        )
        
        # Estimate tokens (1 token ~= 4 chars)
        pack_chunks = []
        used_tokens = 0
        
        for chunk in chunks:
            text = chunk.get("text", "")
            est_tokens = len(text) // 4
            
            if used_tokens + est_tokens > available_tokens:
                break
            
            pack_chunks.append(chunk)
            used_tokens += est_tokens
        
        coverage_pct = (used_tokens / available_tokens * 100) if available_tokens > 0 else 0
        
        return {
            "query": query,
            "chunks": pack_chunks,
            "tokens_used": used_tokens,
            "available_tokens": available_tokens,
            "coverage_pct": coverage_pct,
        }
    
    def _generate_prompts(
        self,
        query: str,
        context_pack: dict[str, Any],
    ) -> tuple[str, str]:
        """Generate system prompt and user prompt template."""
        
        # System prompt with context
        system_prompt = f"""You are a helpful AI assistant with access to the following context.

Use the provided context to answer questions accurately and cite sources.

Context:
{self._format_context_for_prompt(context_pack['chunks'])}

Important:
- Always cite sources by document name
- If information is not in the context, say so
- Provide accurate, helpful responses"""
        
        # User prompt template
        user_template = f"""Question: {query}

Please answer based on the provided context. If you don't find relevant information, indicate what would be needed to answer fully."""
        
        return system_prompt, user_template
    
    def _format_context_for_prompt(self, chunks: list[dict[str, Any]]) -> str:
        """Format chunks for inclusion in prompt."""
        
        lines = []
        for i, chunk in enumerate(chunks, 1):
            lines.append(f"[Document {i}: {chunk.get('filename', 'Unknown')}]")
            lines.append(chunk.get("text", "")[:500])  # Truncate for preview
            lines.append("")
        
        return "\n".join(lines)
    
    def _export_formats(
        self,
        query: str,
        context_pack: dict[str, Any],
        system_prompt: str,
        user_template: str,
        output_dir: Path,
    ) -> list[str]:
        """Export context in multiple formats."""
        
        formats = []
        base_name = self._sanitize_filename(query)
        
        # Markdown format
        if self.config.include_markdown:
            md_path = output_dir / f"{base_name}_context.md"
            self._export_markdown(context_pack, system_prompt, md_path)
            formats.append("markdown")
        
        # JSON format (structured)
        if self.config.include_json:
            json_path = output_dir / f"{base_name}_context.json"
            self._export_json(context_pack, system_prompt, user_template, json_path)
            formats.append("json")
        
        # Prompt format (ready for LLM)
        if self.config.include_prompts:
            prompt_path = output_dir / f"{base_name}_prompt.txt"
            self._export_prompt(system_prompt, user_template, prompt_path)
            formats.append("prompt")
        
        return formats
    
    def _export_markdown(
        self,
        context_pack: dict[str, Any],
        system_prompt: str,
        output_path: Path,
    ) -> None:
        """Export as Markdown."""
        
        lines = [
            "# Context Pack",
            f"\n## Query\n{context_pack['query']}",
            f"\n## System Prompt\n```\n{system_prompt}\n```",
            f"\n## Context Chunks ({len(context_pack['chunks'])} sources)",
        ]
        
        for chunk in context_pack['chunks']:
            lines.append(f"\n### {chunk.get('filename')}")
            lines.append(chunk.get("text", "")[:1000])
        
        output_path.write_text("\n".join(lines))
    
    def _export_json(
        self,
        context_pack: dict[str, Any],
        system_prompt: str,
        user_template: str,
        output_path: Path,
    ) -> None:
        """Export as JSON (API-ready format)."""
        
        data = {
            "query": context_pack["query"],
            "tokens_used": context_pack["tokens_used"],
            "coverage_pct": context_pack["coverage_pct"],
            "system_prompt": system_prompt,
            "user_prompt_template": user_template,
            "chunks": [
                {
                    "source": chunk.get("filename"),
                    "text": chunk.get("text"),
                    "score": chunk.get("score"),
                }
                for chunk in context_pack["chunks"]
            ],
        }
        
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
    
    def _export_prompt(
        self,
        system_prompt: str,
        user_template: str,
        output_path: Path,
    ) -> None:
        """Export as plain text prompt (ready to paste into ChatGPT/Claude)."""
        
        content = f"""SYSTEM PROMPT:
{system_prompt}

---

USER PROMPT:
{user_template}

---

[Paste both sections into your LLM of choice]"""
        
        output_path.write_text(content)
    
    def _sanitize_filename(self, text: str) -> str:
        """Convert text to safe filename."""
        import re
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"[\s]+", "_", text)
        return text.lower()[:50]


class AgentPromptBuilder:
    """Builds agent-ready prompts with context."""
    
    def __init__(self, config: ContextInjectionConfig | None = None) -> None:
        self.config = config or ContextInjectionConfig()
    
    def build_agent_system_prompt(
        self,
        agent_role: str,
        context_chunks: list[dict[str, Any]],
        capabilities: list[str] | None = None,
    ) -> str:
        """Build system prompt for AI agent."""
        
        capabilities = capabilities or ["answer questions", "retrieve information", "summarize content"]
        
        prompt = f"""You are {agent_role}.

Your capabilities:
{chr(10).join(f"- {cap}" for cap in capabilities)}

You have access to the following context documents. Reference them when answering questions.

CONTEXT DOCUMENTS:
{self._format_context(context_chunks)}

When answering:
1. Use the provided context as your primary source
2. Always cite which document your information comes from
3. Be accurate and honest about limitations
4. Ask clarifying questions if needed
5. Admit when you don't have sufficient information"""
        
        return prompt
    
    def build_agent_task_prompt(
        self,
        task: str,
        context_chunks: list[dict[str, Any]],
        constraints: list[str] | None = None,
    ) -> str:
        """Build task prompt for agent execution."""
        
        constraints = constraints or []
        
        prompt = f"""Task: {task}

Available Context:
{self._format_context(context_chunks)}

Constraints:
{chr(10).join(f"- {c}" for c in constraints) if constraints else "- Use only provided context"}

Please proceed with the task, citing sources as needed."""
        
        return prompt
    
    def _format_context(self, chunks: list[dict[str, Any]]) -> str:
        """Format context for agent prompt."""
        
        lines = []
        for i, chunk in enumerate(chunks, 1):
            lines.append(f"\n[{i}] {chunk.get('filename', 'Unknown')}")
            text = chunk.get("text", "")[:800]
            lines.append(text)
        
        return "\n".join(lines)
