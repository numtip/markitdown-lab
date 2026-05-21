# Retrieval Quality Metrics

## Overview

The Retrieval Quality Metrics module provides comprehensive analysis of retrieval performance, including relevance scoring, overlap detection, duplicate tracking, and embedding similarity measurement.

## Metrics Architecture

### Per-Chunk Metrics (`ChunkMetrics`)

Each retrieved chunk is evaluated on multiple dimensions:

- **Relevance Score** (0-1): Direct query scoring
- **BM25 Score**: Keyword frequency-based scoring
- **Semantic Score**: Embedding cosine similarity
- **Combined Score**: Weighted hybrid score (40% BM25 + 60% semantic)
- **Overlap Count**: Number of overlapping chunks
- **Overlap Ratio**: Jaccard similarity with other chunks
- **Duplicate Status**: Whether chunk originates from duplicate file
- **Position**: "start" | "middle" | "end" in source file

### Retrieval Session Metrics (`RetrievalMetrics`)

Aggregated metrics for a complete retrieval session:

- **Average Relevance**: Mean of all chunk relevance scores
- **Average Hybrid Score**: Mean combined scores
- **Max Overlap Ratio**: Highest overlap between any two chunks
- **Duplicate Rate**: Percentage of results from duplicate files
- **Unique Files**: Count of distinct source files
- **Unique Chunks**: Count of distinct chunks
- **Chunk Spread**: Standard deviation of file IDs (diversity metric)
- **Rerank Improvement**: Score delta after reranking
- **Rerank Changes**: Number of positions altered

## Quality Analyzer

### Usage

```python
from pathlib import Path
from retrieval_quality import RetrievalQualityAnalyzer

analyzer = RetrievalQualityAnalyzer(
    Path("output/index.db"),
    embed_model="sentence-transformers/all-MiniLM-L6-v2"
)

# Analyze results from a search
metrics = analyzer.analyze_retrieval(
    query="design patterns",
    results=[
        {"chunk_id": 1, "file_id": 10, "text": "...", "score": 0.92},
        {"chunk_id": 2, "file_id": 11, "text": "...", "score": 0.87},
    ],
    include_overlap=True,
)

# Export metrics
analyzer.export_metrics(metrics, Path("metrics.json"))
analyzer.close()
```

### Key Methods

#### `analyze_retrieval()`

Analyzes a single retrieval session.

**Parameters:**
- `query` (str): The search query
- `results` (list): Retrieved chunks with scores
- `include_overlap` (bool): Whether to calculate overlap metrics
- `rerank` (bool): Whether to apply reranking

**Returns:** `RetrievalMetrics` object

#### `export_metrics()`

Exports metrics to JSON file with full detail.

### Scoring Methods

#### BM25 Scoring

Approximates BM25 using term frequency and length normalization:

```
score = Σ log(1 + freq(term)) / (1 + log(doc_length))
```

**Characteristics:**
- Rewards multiple occurrences of query terms
- Penalizes very long documents
- Works well for keyword emphasis

#### Semantic Scoring

Cosine similarity between query and chunk embeddings:

```
similarity = (vec1 · vec2) / (||vec1|| × ||vec2||)
```

**Range:** 0-1 (1 = identical semantic meaning)

#### Hybrid Scoring

Weighted combination:

```
hybrid_score = 0.4 × bm25 + 0.6 × semantic
```

The weights can be adjusted based on use case:
- Exact match required? → Increase BM25 weight
- Semantic relevance critical? → Increase semantic weight

#### Overlap Detection (Jaccard Similarity)

Word-level similarity between chunks:

```
jaccard = |intersection| / |union|
```

**Use Case:** Identify redundant results

## Benchmark System

### Running Benchmarks

```python
from retrieval_quality import RetrievalBenchmark

benchmark = RetrievalBenchmark(db_path, embed_model="...")

queries = [
    "architecture patterns",
    "error handling",
    "performance optimization",
    "testing strategies",
]

benchmark.run_benchmark(
    queries,
    query_service,
    limit=10,
    include_overlap=True,
)

summary = benchmark.get_summary()
print(f"Total queries: {summary['total_queries']}")
print(f"Avg results: {summary['avg_results_per_query']}")
print(f"Avg hybrid score: {summary['avg_hybrid_score']}")

benchmark.close()
```

### Benchmark Summary

Returns aggregated statistics:

```json
{
  "total_queries": 4,
  "avg_results_per_query": 9.5,
  "avg_avg_relevance": 0.642,
  "avg_hybrid_score": 0.618,
  "max_overlap_overall": 0.75,
  "avg_duplicate_rate": 0.12,
  "queries": [
    {
      "query": "architecture patterns",
      "num_results": 10,
      "avg_hybrid_score": 0.65,
      "duplicate_rate": 0.1
    }
  ]
}
```

## Quality Thresholds

### Recommended Targets

| Metric | Good | Excellent | Notes |
|--------|------|-----------|-------|
| Avg Hybrid Score | > 0.5 | > 0.7 | Query-specific relevance |
| Duplicate Rate | < 20% | < 5% | % of results from duplicate files |
| Max Overlap Ratio | < 0.7 | < 0.5 | Chunk redundancy |
| Unique Files | > 0.5×results | > 0.8×results | Result diversity |
| Embedding Coverage | > 50% | > 80% | % of chunks embedded |

## Common Issues & Solutions

### Issue: Low Average Hybrid Scores

**Cause:** Query doesn't match index well
- Try: Refine query terms
- Check: Are embeddings up-to-date?
- Inspect: BM25 vs semantic component

### Issue: High Duplicate Rate

**Cause:** Dataset has many duplicate files
- Check: Duplicate detection in ingestion
- Verify: SHA-256 hash accuracy
- Review: Chunks table for repeated content

### Issue: High Overlap Ratios

**Cause:** Chunks are too large or poorly separated
- Reduce: Chunk size in ingest config
- Check: Chunking strategy consistency
- Consider: Semantic overlap vs string overlap

### Issue: Low Embedding Coverage

**Cause:** Embeddings not generated for all chunks
- Rerun: Ingestion with `--embed` flag
- Check: Embedding backend status
- Verify: chunks_embeddings table population

## Integration with Dashboard

The Streamlit dashboard includes a dedicated **Quality Metrics** tab that:

1. Accepts a query and result limit
2. Runs hybrid search
3. Analyzes quality metrics
4. Displays per-chunk breakdown
5. Exports metrics as JSON

```bash
streamlit run scripts/dashboard.py
```

Navigate to "📈 Quality Metrics" tab to analyze specific searches.

## Performance Considerations

- **Overlap Calculation:** O(n²) for n results; limited to top results
- **Embedding Similarity:** O(n × d) for n results, d dimensions
- **Full Benchmark:** Takes 1-2 minutes for 10 queries with full analysis

For large datasets:
- Use `include_overlap=False` to skip overlap analysis
- Limit results to top 20 for embedding operations
- Cache metrics for repeated queries

## Extension Points

### Custom Scoring Functions

```python
class CustomAnalyzer(RetrievalQualityAnalyzer):
    def _custom_score(self, query, text):
        # Your scoring logic
        return score_value

    def analyze_retrieval(self, ...):
        # Override to use custom scoring
        pass
```

### Custom Overlap Detection

Replace Jaccard with semantic overlap:

```python
def _calculate_overlap(self, text1, text2):
    # Use embeddings instead of word matching
    return self._cosine_similarity(
        self._embed_text(text1),
        self._embed_text(text2)
    )
```

## See Also

- [CONTEXT_PACKS.md](CONTEXT_PACKS.md) - Token-aware context generation
- [REAL_WORLD_VALIDATION.md](REAL_WORLD_VALIDATION.md) - Validation strategy
- [INGESTION_PIPELINE.md](INGESTION_PIPELINE.md) - Index creation
