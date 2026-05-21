# Context Pack Generation

## Overview

Context packs are token-aware bundles of retrieved chunks formatted for direct consumption by LLMs. They abstract away token counting and budget management, making it easy to create perfectly-sized prompts for GPT-3.5, GPT-4, Claude, Codex, and other models.

## Core Concepts

### Token Budget

Each context pack operates under a token budget:

```python
from context_packs import TokenBudget

budget = TokenBudget(
    total_tokens=4000,
    reserve_for_prompt=500,      # Tokens reserved for user query
    reserve_for_response=500,    # Tokens reserved for model response
)

print(budget.available_for_context)  # 3000 tokens
```

The context pack will not exceed `available_for_context` tokens.

### Context Chunk

Individual chunk with metadata:

```python
@dataclass
class ContextChunk:
    chunk_id: int
    file_id: int
    filename: str
    relative_path: str
    source_path: str
    text: str
    section_number: int
    
    relevance_score: float
    file_position: str  # "start" | "middle" | "end"
    char_length: int
    token_count: int
```

### Context Pack

Complete bundle with metadata:

```python
pack = generator.generate_pack(
    query="design patterns",
    results=[...],
    budget=budget,
)

# Inspect
print(f"Chunks: {len(pack.chunks)}")
print(f"Tokens used: {pack.total_tokens}")
print(f"Coverage: {pack.coverage_pct:.1f}%")
```

## Token Counting

The module uses OpenAI's `tiktoken` library for accurate token counting:

```python
from context_packs import ContextPackGenerator

generator = ContextPackGenerator(encoding_name="cl100k_base")
tokens = generator._count_tokens("Hello world")  # 2
```

**Supported Encodings:**
- `cl100k_base` - GPT-3.5, GPT-4 (default)
- `p50k_base` - Codex, GPT-3
- `r50k_base` - Legacy models

**Fallback:** If tiktoken unavailable, uses ~1 token per 4 characters.

## Pre-built Budgets

### GPT-3.5 API

```python
budget = BudgetCalculator.gpt35_api_call(max_tokens=2048)
# Results in: total=2048, available_for_context=1048
```

### GPT-4

```python
budget = BudgetCalculator.gpt4_api_call(max_tokens=4096)
# Results in: total=4096, available_for_context=3096
```

### Codex

```python
budget = BudgetCalculator.codex_completion(max_tokens=4000)
# Results in: total=4000, available_for_context=2800
```

### Claude Sonnet

```python
budget = BudgetCalculator.claude_sonnet(max_tokens=8000)
# Results in: total=8000, available_for_context=6000
```

## Generation Workflow

### Basic Usage

```python
from pathlib import Path
from hybrid_retrieval import HybridRetriever
from context_packs import ContextPackGenerator, BudgetCalculator

# 1. Search for relevant chunks
retriever = HybridRetriever(Path("output/index.db"))
results = retriever.hybrid_search(
    "microservices architecture",
    limit=30,
    keyword_weight=0.4,
    semantic_weight=0.6,
    rerank=True,
)

# 2. Convert to format for pack generator
result_dicts = [
    {
        "chunk_id": r.chunk_id,
        "file_id": r.file_id,
        "filename": r.filename,
        "relative_path": r.relative_path,
        "source_path": r.source_path,
        "text": r.text,
        "score": r.hybrid_score,
    }
    for r in results
]

# 3. Generate pack with GPT-4 budget
generator = ContextPackGenerator()
pack = generator.generate_pack(
    query="microservices architecture",
    results=result_dicts,
    budget=BudgetCalculator.gpt4_api_call(8000),
    include_metadata=True,
)

# 4. Export in preferred format
paths = generator.export_as_bundle(
    pack,
    Path("exports"),
    formats=["markdown", "json", "jsonl"],
)
print(f"Exported: {paths}")
```

## Export Formats

### Markdown (GPT/Claude)

Best for human consumption and LLM context:

```python
generator.export_as_markdown(pack, Path("context.md"))
```

**Output Structure:**
- Frontmatter with metadata
- Query and token budget info
- File summary
- Numbered chunks with relevance scores
- Full text for each chunk

**Use Case:** Paste into ChatGPT, Claude, or other chat interfaces

### JSON (API/Structured)

For programmatic consumption:

```python
generator.export_as_json(
    pack,
    Path("context.json"),
    include_full_text=True
)
```

**Structure:**
```json
{
  "query": "microservices architecture",
  "created_at": "2026-05-22T...",
  "tokens": {
    "total": 4096,
    "available_budget": 3096,
    "coverage_pct": 87.5
  },
  "chunks": [
    {
      "section": 1,
      "chunk_id": 42,
      "filename": "arch.md",
      "relevance": 0.92,
      "tokens": 150,
      "text": "..."
    }
  ]
}
```

**Use Case:** API calls, prompt engineering pipelines

### JSONL (Line-Delimited)

One chunk per line for streaming:

```python
generator.export_as_jsonl(pack, Path("context.jsonl"))
```

**Format:**
```jsonl
{"query": "...", "section": 1, "chunk_id": 42, "text": "..."}
{"query": "...", "section": 2, "chunk_id": 43, "text": "..."}
```

**Use Case:** Streaming processors, batch jobs

## Bundle Export

Export all formats at once:

```python
paths = generator.export_as_bundle(
    pack,
    output_dir=Path("exports/my_query"),
    formats=["markdown", "json", "jsonl"],
)

# Returns mapping of format -> path
print(paths)
# {'markdown': Path('.../.md'), 'json': Path('.../.json'), ...}
```

**Files Created:**
- `{query}.md` - Markdown version
- `{query}.json` - JSON version
- `{query}.jsonl` - JSONL version
- `{query}_metadata.json` - Pack metadata

## Pack Deduplication

Automatically removes duplicate chunks:

```python
pack = generator.generate_pack(
    query="...",
    results=results,
    budget=budget,
    deduplicate=True,  # Remove duplicate chunks
)
```

Deduplication is based on `chunk_id` equality.

## Token-Aware Inclusion Strategy

The generator includes chunks in priority order:

1. **Sorted by score:** Highest relevance first
2. **Token budget:** Stop adding chunks when limit reached
3. **Partial chunks:** Can't be split, so inclusion is all-or-nothing

Example: With 3000 available tokens and chunks of sizes [500, 600, 700, 800, 900]:
- Includes: [500, 600, 700] = 1800 tokens (coverage: 60%)
- Skips: [800, 900] (would exceed budget)

## Metadata Tracking

Each pack includes automatically calculated:

```json
{
  "total_chunks_retrieved": 30,
  "chunks_included": 8,
  "avg_relevance_score": 0.76,
  "file_diversity": 5
isDuplicate}
```

## Integration with Dashboard

### Dashboard Workflow

1. **Search Tab:**
   - Performs hybrid search
   - Shows top N results

2. **Context Packs Tab:**
   - Accept query
   - Select LLM model (preset budgets)
   - Set custom token limit if needed
   - Generate pack
   - Preview first 3 chunks
   - Download in preferred format

```bash
streamlit run scripts/dashboard.py
# Navigate to "📦 Context Packs" tab
```

### Quick Start in Dashboard

```
1. Type query: "error handling strategies"
2. Set results limit: 20
3. Select model: "GPT-4 (4K tokens)"
4. Click "Generate Pack"
5. Preview chunks
6. Download Markdown
7. Paste into ChatGPT
```

## Advanced Usage

### Custom Token Budgets

```python
budget = TokenBudget(
    total_tokens=2000,
    reserve_for_prompt=200,
    reserve_for_response=100,
)
# available_for_context = 1700 tokens
```

### Filtering Before Generation

```python
# Filter results before pack generation
high_relevance = [r for r in results if r.get("hybrid_score", 0) > 0.6]

pack = generator.generate_pack(
    query="...",
    results=high_relevance,
    budget=budget,
)
```

### Metadata Customization

```python
@dataclass
class ContextChunk:
    # ... standard fields ...
    custom_field: str = ""

# Extend pack generation to populate custom fields
```

## Real-World Scenarios

### Scenario 1: Quick ChatGPT Prompt

```python
# Small budget for chat context
budget = BudgetCalculator.gpt35_api_call(1024)

pack = generator.generate_pack(
    "How do I implement caching?",
    results,
    budget,
)

generator.export_as_markdown(pack, Path("temp.md"))
# Copy paste into ChatGPT ✓
```

### Scenario 2: Codex Code Generation

```python
# Codex-optimized budget
budget = BudgetCalculator.codex_completion(4000)

pack = generator.generate_pack(
    "Generate auth middleware",
    results,
    budget,
)

generator.export_as_json(pack, Path("codex_context.json"))
# Use with OpenAI Codex API ✓
```

### Scenario 3: API Documentation Pipeline

```python
# Large budget for comprehensive context
budget = TokenBudget(total_tokens=8000)

for query in ["REST design", "GraphQL schema", "Rate limiting"]:
    results = retriever.hybrid_search(query, limit=40)
    pack = generator.generate_pack(query, results, budget)
    
    paths = generator.export_as_bundle(
        pack,
        Path("exports") / query.replace(" ", "_"),
    )
```

## Performance Tips

- **Fast generation:** Use markdown export only
- **Batch operations:** Generate multiple packs in sequence
- **Memory:** Stream large JSONL files instead of loading all chunks
- **Token counting:** Disable for speed if using fallback estimation

## See Also

- [RETRIEVAL_QUALITY.md](RETRIEVAL_QUALITY.md) - Quality metrics
- [REAL_WORLD_VALIDATION.md](REAL_WORLD_VALIDATION.md) - Validation
- [LOCAL_UI.md](LOCAL_UI.md) - Dashboard guide
