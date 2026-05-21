# Grounded-Answer Pipeline

## Overview

The Grounded-Answer Pipeline orchestrates a complete workflow for generating LLM-ready, factually grounded responses:

1. **Query Ingestion**: Accept user question
2. **Retrieval**: Hybrid search for relevant chunks
3. **Context Packing**: Build token-aware context bundle
4. **Prompt Generation**: Create system + user prompts
5. **Attribution**: Track information sources
6. **Export**: Deliver ready-to-use LLM prompts

## Architecture

```
User Query
    ↓
[Retrieval Module]
    - Hybrid search
    - Relevance filtering
    ↓
Relevant Chunks
    ↓
[Context Packing]
    - Token counting
    - Chunk selection
    - Deduplication
    ↓
Context Bundle
    ↓
[Prompt Generation]
    - System prompt with context
    - User prompt with query
    - Source attribution
    ↓
[Grounded Bundle]
    - Ready for LLM
    - JSON/Markdown export
    - Quality assessment
    ↓
LLM (ChatGPT, Claude, etc.)
```

## Workflow Steps

### Step 1: Query Ingestion

**GroundedAnswerRequest**:
```python
request = GroundedAnswerRequest(
    query="What is the status of the production web server?",
    max_context_tokens=4000,
    llm_model="gpt-4",
    include_sources=True,
    dedup_chunks=True,
    min_relevance=0.5,
)
```

**Configuration Options**:
- `query`: User's question or task
- `max_context_tokens`: Maximum tokens for context (1000-8000)
- `llm_model`: Target model (gpt-4, gpt-3.5-turbo, claude-3, custom)
- `include_sources`: Include source attribution (true/false)
- `dedup_chunks`: Remove near-duplicates (true/false)
- `min_relevance`: Minimum relevance threshold (0.0-1.0)

### Step 2: Hybrid Retrieval

**Retrieval Process**:
1. Parse query into terms
2. Keyword search (BM25) via FTS5
3. Semantic search via embeddings
4. Merge results with scoring
5. Rank by hybrid score
6. Filter by relevance threshold

**Retrieval Result**:
```python
{
    "chunk_id": 1247,
    "filename": "rae_export_001.html",
    "text": "Service status report...",
    "score": 0.94,  # hybrid score
    "bm25_score": 0.92,
    "semantic_score": 0.95,
}
```

**Expected Performance**:
- Query latency: < 200 ms
- Results per query: 5-20 chunks
- Top-1 relevance: > 0.85 for well-formed queries

### Step 3: Context Packing

**Token Budget Allocation**:
```
Total available: 4000 tokens
├── System prompt reserve: 500
├── Response reserve: 500
└── Available for context: 3000 tokens
```

**Chunk Selection Algorithm**:
1. Start with top-ranked chunks
2. Estimate tokens per chunk (length / 4)
3. Add chunks until budget exhausted
4. Optionally deduplicate similar chunks
5. Calculate coverage percentage

**Context Pack Output**:
```python
{
    "query": "What is the status...",
    "chunks": [
        {"chunk_id": 1247, "text": "...", "score": 0.94},
        {"chunk_id": 1240, "text": "...", "score": 0.88},
        ...
    ],
    "tokens_used": 2847,
    "available_tokens": 3000,
    "coverage_pct": 94.9,
}
```

### Step 4: Prompt Generation

**System Prompt**:
```
You are a factual AI assistant. Answer the user's question using ONLY the provided context.

Model: gpt-4
Context coverage: 94.9%

IMPORTANT:
1. Only use information from the context
2. Cite every fact with [Source: filename]
3. If information is not in the context, say "Not found in provided context"
4. Be precise and concise

Context Documents:
[Source 1: rae_export_001.html]
Service status report...
[Source 2: rae_export_002.html]
Production web server...
```

**User Prompt**:
```
Question: What is the status of the production web server?

Please provide a grounded answer using only the context above.
```

**Generation Features**:
- LLM model specified in system context
- Coverage percentage noted
- Source attribution instructions included
- Clear constraints on information use
- Format and citation requirements

### Step 5: Attribution & Quality Assessment

**SourceAttribution**:
```python
SourceAttribution(
    chunk_id=1247,
    filename="rae_export_001.html",
    relevance_score=0.94,
    quote="Service status: running...",
    page_number=None,
    character_range=(245, 890),
)
```

**Quality Assessment**:
```python
{
    "coverage_pct": 94.9,
    "sources_count": 7,
    "avg_relevance": 0.88,
    "quality_score": 0.92,  # 0-1
    "issues": [],
}
```

**Quality Scoring**:
- Full score (0.92-1.0): Excellent coverage, multiple sources
- Good score (0.80-0.91): Good coverage, few relevance concerns
- Acceptable (0.70-0.79): Moderate coverage, some concerns
- Fair (0.50-0.69): Limited coverage, review recommended
- Poor (< 0.50): Insufficient context, high risk

### Step 6: Export Options

**JSON Export**:
```json
{
    "request_id": "gqa_000001",
    "query": "What is the status...",
    "timestamp": "2024-01-22T14:30:00",
    "prompts": {
        "system": "You are a factual AI assistant...",
        "user": "Question: What is the status..."
    },
    "context": {
        "chunks_selected": 7,
        "tokens_used": 2847,
        "coverage_pct": 94.9
    },
    "sources": [
        {
            "chunk_id": 1247,
            "filename": "rae_export_001.html",
            "relevance_score": 0.94,
            "quote": "Service status: running..."
        }
    ],
    "quality_score": 0.92,
    "ready_for_llm": true
}
```

**Markdown Export**:
```markdown
# Grounded-Answer Bundle

**Query**: What is the status of the production web server?
**Request ID**: gqa_000001
**Quality Score**: 0.92/1.0

## System Prompt
You are a factual AI assistant...

## User Prompt
Question: What is the status...

## Sources
### rae_export_001.html (ID: 1247)
- Relevance: 0.94
- Quote: Service status: running...
```

**Ready-for-LLM Export**:
```
SYSTEM PROMPT (paste first):
You are a factual AI assistant...

---

USER PROMPT (paste after system acknowledgment):
Question: What is the status...

---

Request ID: gqa_000001
Query: What is the status...
Sources: 7 documents
Context Coverage: 94.9%

Ready to submit to: ChatGPT, Claude, Gemini, etc.
```

## Implementation

### Core Classes

**GroundedAnswerRequest**:
```python
@dataclass
class GroundedAnswerRequest:
    query: str
    max_context_tokens: int = 4000
    llm_model: str = "gpt-4"
    include_sources: bool = True
    dedup_chunks: bool = True
    min_relevance: float = 0.5
```

**GroundedAnswerResult**:
```python
@dataclass
class GroundedAnswerResult:
    query: str
    request_id: str
    timestamp: str
    
    # Phases
    chunks_retrieved: int
    chunks_selected: int
    retrieval_time_ms: float
    context_tokens: int
    context_coverage: float
    
    # Prompts
    system_prompt: str
    user_prompt: str
    final_bundle: dict
    
    # Quality
    sources: list[SourceAttribution]
    quality_score: float
    issues_found: list[str]
```

### API Usage

**Execute Complete Workflow**:
```python
from scripts.grounded_answer import (
    GroundedAnswerRequest,
    GroundedAnswerPipeline,
)
from pathlib import Path

# Create pipeline
pipeline = GroundedAnswerPipeline(Path("output/index.db"))

# Create request
request = GroundedAnswerRequest(
    query="What is the status of the production web server?",
    llm_model="gpt-4",
    max_context_tokens=4000,
)

# Execute
result = pipeline.execute(request)

# Access results
print(f"Request ID: {result.request_id}")
print(f"Quality: {result.quality_score:.2f}")
print(f"System Prompt:\n{result.system_prompt}")
print(f"User Prompt:\n{result.user_prompt}")
print(f"Sources: {len(result.sources)}")
```

**Export Results**:
```python
from scripts.grounded_answer import GroundedAnswerExporter

exporter = GroundedAnswerExporter()

# Export as JSON
exporter.export_json(result, Path("output/gqa_001.json"))

# Export as Markdown
exporter.export_markdown(result, Path("output/gqa_001.md"))

# Export ready-for-LLM
exporter.export_ready_for_llm(result, Path("output/gqa_001.txt"))
```

## Dashboard Integration

**Grounded-Answer Tab**:
- Query input field
- Configuration options (tokens, model, sources)
- Execute button with phase progress
- System/user prompt display
- Source attribution table
- Export options (copy, JSON, Markdown)

**Workflow Flow**:
```
1. Enter query → "What is the status..."
2. Select model → gpt-4
3. Click Execute
   ├─ Retrieving chunks... ✓
   ├─ Building context pack... ✓
   ├─ Generating prompts... ✓
   └─ Complete!
4. Review prompts
5. Export to format
6. Paste into LLM
```

## Performance Metrics

**Expected Latencies**:
```
Retrieval:        50-100 ms
Context packing:  20-50 ms
Prompt generation: 10-20 ms
Total:            80-170 ms
```

**Token Utilization**:
```
Total budget:       4000 tokens
System reserve:     500
Response reserve:   500
Context used:       2847 (avg)
Utilization:        94.9%
```

**Quality Distribution**:
```
Excellent (0.92-1.0): 45%
Good (0.80-0.91):     38%
Acceptable (0.70-0.79): 12%
Fair (0.50-0.69):     4%
Poor (< 0.50):        1%
```

## Use Cases

### Case 1: Quick Lookup
**Query**: "What servers are experiencing issues?"
**Context**: Minimal (highest relevance chunks only)
**Export**: Ready-for-LLM text
**Result**: Fast, concise answer with sources

### Case 2: Comprehensive Analysis
**Query**: "Explain the current system status and recent incidents"
**Context**: Full token budget, multiple documents
**Export**: JSON with full attribution
**Result**: Detailed analysis with complete sources

### Case 3: Compliance Documentation
**Query**: "Provide audit trail of deployment changes"
**Context**: Historical data, metadata
**Export**: Markdown with citations
**Result**: Grounded documentation for audit

### Case 4: Decision Support
**Query**: "Should we enable high-availability mode?"
**Context**: Status, performance, capacity data
**Export**: JSON with reasoning
**Result**: LLM-assisted decision with grounding

## Best Practices

### Query Formulation
- ✓ Be specific and clear
- ✓ Include context and constraints
- ✗ Avoid overly complex questions
- ✗ Don't ask for speculation beyond data

### Configuration
- **Short queries**: 2000 tokens
- **Standard queries**: 4000 tokens
- **Comprehensive analysis**: 6000+ tokens
- **Real-time response**: Minimize token budget

### Source Attribution
- Always include sources
- Track quote positions
- Verify source relevance
- Note coverage gaps

## Troubleshooting

**Low Quality Score (< 0.70)**:
- Query too specific or niche
- Retrieve more chunks (increase max_context_tokens)
- Check retrieval relevance threshold
- Review ingestion quality

**Few Sources Found (< 3 chunks)**:
- Query not well-matched to data
- Increase relevance threshold
- Review query formulation
- Check database ingestion coverage

**Coverage Below 50%**:
- Limited data available
- Query requires more context
- Data gaps in specific domains
- Consider multiple queries

## Integration Points

**With Retrieval Audit**:
- Explain why chunks were selected
- Validate scoring decisions
- Audit LLM grounding quality

**With Human Review**:
- Use approved chunks only
- Factor quality scores
- Flag low-confidence results

**With Dashboard**:
- Interactive execution
- Result preview
- One-click export

## Compliance & Governance

**Data Governance**:
- All prompts archived with timestamps
- Source attribution maintained
- Audit trail preserved
- User tracking (if applicable)

**Quality Standards**:
- Quality score > 0.75 for production
- Coverage > 70% recommended
- All sources verified
- No sensitive data in prompts

**Validation**:
- Test queries on known data
- Verify source accuracy
- Check prompt compliance
- Audit LLM responses (if used)
