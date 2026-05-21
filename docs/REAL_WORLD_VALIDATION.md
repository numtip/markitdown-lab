# Real-World Ingestion Validation

## Overview

This document describes the validation strategy for real-world document ingestion with mixed formats, large files, and legacy systems. The goal is to ensure stability, data quality, and retrieval effectiveness before production deployment.

## Validation Strategy

### Phase 1: Format Coverage Testing

Test ingest pipeline with all supported formats:

#### Large PDFs (50+ MB)

```bash
rtk scripts/convert_batch.sh input/large-pdfs --profile ai-ready --embed
```

**Metrics:**
- ✓ Files successfully processed
- ✓ OCR text extraction (if applicable)
- ✓ Page boundary detection
- ✓ Chunk alignment with page breaks
- ✓ Embedding completion

#### DOCX Documents

```bash
rtk scripts/convert_batch.sh input/docx-files --profile ai-ready --embed
```

**Quality Checks:**
- ✓ Metadata extraction (author, dates)
- ✓ Table structure preservation
- ✓ List formatting
- ✓ Image captions

#### Legacy HTML

```bash
rtk scripts/convert_batch.sh input/html-archive --profile ai-ready --embed
```

**Quality Checks:**
- ✓ HTML tag handling
- ✓ Script/style removal
- ✓ Link preservation
- ✓ Code block formatting

#### Mixed Folder Ingestion

```bash
rtk scripts/convert_batch.sh input/mixed-content --profile ai-ready --embed
```

**Metrics:**
- ✓ Failure rate by type
- ✓ Average chunks per file type
- ✓ Processing time distribution
- ✓ Size ratio (source vs markdown)

### Phase 2: Data Quality Validation

Run analytics and quality checks:

```bash
# 1. Generate analytics report
rtk python3 -c "
from pathlib import Path
from scripts.ingestion_analytics import IngestionAnalyzer

analyzer = IngestionAnalyzer(Path('output/index.db'))
analytics = analyzer.analyze_current_state()
print(analyzer.generate_report(analytics))
analyzer.export_analytics(analytics, Path('logs/analytics.json'))
analyzer.close()
"

# 2. Check duplicate detection
rtk sqlite3 output/index.db \
  "SELECT COUNT(*), COUNT(DISTINCT chunk_id) FROM duplicate_relationships"

# 3. Verify embedding coverage
rtk sqlite3 output/index.db \
  "SELECT COUNT(*) FROM chunks WHERE char_length > 0; \
   SELECT COUNT(*) FROM embeddings WHERE vector_blob IS NOT NULL"
```

**Expected Results:**

| Metric | Target | Notes |
|--------|--------|-------|
| Success Rate | > 90% | % of files processed |
| Duplicate Ratio | < 15% | % of chunks that are duplicates |
| Embedding Coverage | > 80% | % of chunks with embeddings |
| Avg Chunk Size | 100-500 chars | Based on chunk_size setting |
| Failed File Count | < 5% | Issues by extension |

### Phase 3: Retrieval Quality Benchmarks

Run comprehensive retrieval tests:

```bash
# Via dashboard
rtk streamlit run scripts/dashboard.py
# Navigate to "🧪 Benchmarks" tab

# Or programmatically
rtk python3 << 'EOF'
from pathlib import Path
from scripts.hybrid_retrieval import HybridRetriever
from scripts.retrieval_quality import RetrievalBenchmark
from scripts.query_layer import QueryService

db = Path("output/index.db")
benchmark = RetrievalBenchmark(db)

queries = [
    "system architecture",
    "error handling",
    "performance optimization",
    "security best practices",
    "API design patterns",
    "testing strategies",
    "deployment process",
    "monitoring and logging",
    "caching mechanisms",
    "database queries",
]

service = QueryService(db)
benchmark.run_benchmark(queries, service, limit=10)
summary = benchmark.get_summary()

import json
with open("logs/benchmark_results.json", "w") as f:
    json.dump(summary, f, indent=2)

benchmark.close()
EOF
```

**Benchmark Metrics:**

```json
{
  "total_queries": 10,
  "avg_results_per_query": 8.5,
  "avg_avg_relevance": 0.68,
  "avg_hybrid_score": 0.65,
  "max_overlap_overall": 0.72,
  "avg_duplicate_rate": 0.08
}
```

**Pass Criteria:**
- ✓ avg_hybrid_score > 0.60
- ✓ avg_duplicate_rate < 0.15
- ✓ max_overlap_overall < 0.80

### Phase 4: Context Pack Generation Testing

Test context pack generation across budgets:

```bash
rtk python3 << 'EOF'
from pathlib import Path
from scripts.hybrid_retrieval import HybridRetriever
from scripts.context_packs import ContextPackGenerator, BudgetCalculator

retriever = HybridRetriever(Path("output/index.db"))
generator = ContextPackGenerator()

queries = [
    "microservices architecture",
    "database optimization",
    "API versioning",
]

budgets = {
    "GPT-3.5": BudgetCalculator.gpt35_api_call(2048),
    "GPT-4": BudgetCalculator.gpt4_api_call(4096),
    "Claude": BudgetCalculator.claude_sonnet(8000),
}

results_summary = {}

for query in queries:
    results = retriever.hybrid_search(query, limit=20)
    result_dicts = [{
        "chunk_id": r.chunk_id,
        "file_id": r.file_id,
        "filename": r.filename,
        "relative_path": r.relative_path,
        "source_path": r.source_path,
        "text": r.text,
        "score": r.hybrid_score,
    } for r in results]
    
    for budget_name, budget in budgets.items():
        pack = generator.generate_pack(
            query,
            result_dicts,
            budget=budget,
        )
        
        results_summary[f"{query}_{budget_name}"] = {
            "chunks_included": len(pack.chunks),
            "tokens_used": pack.total_tokens,
            "coverage_pct": pack.coverage_pct,
        }

import json
with open("logs/context_pack_summary.json", "w") as f:
    json.dump(results_summary, f, indent=2)
EOF
```

**Pass Criteria:**
- ✓ All exports succeed
- ✓ No token budget exceeded
- ✓ Coverage > 50% for all budgets

### Phase 5: Stress Testing

Test system under load:

```bash
# Large batch ingestion (100+ files)
rtk find input/stress-test -type f | wc -l
rtk time scripts/convert_batch.sh input/stress-test --profile ai-ready --embed

# Monitor database
rtk du -sh output/index.db
rtk sqlite3 output/index.db "SELECT COUNT(*) FROM chunks"
```

**Metrics:**
- Processing time per file
- Memory usage stability
- Database file size growth
- Chunk deduplication effectiveness

## Test Datasets

### Recommended Real-World Datasets

#### Technical Documentation
- Architecture decisions
- API references
- Integration guides
- Troubleshooting docs

**Expected:** 500+ MD files, 10-50 MB total

#### Software Repositories
- README files
- Code comments extracted
- Issue discussions
- Commit messages

**Expected:** 200-1000 files, 20-100 MB total

#### Legacy Content
- Exported HTML archives
- Scanned PDFs
- Old Word documents
- Spreadsheet exports

**Expected:** Mixed quality, 50-200 files, 50-500 MB total

#### Edge Cases
- Empty files
- Binary files (should fail gracefully)
- Corrupted archives
- Unicode edge cases (CJK, emoji, RTL)

**Expected:** < 10% failure rate is acceptable

### Creating Test Datasets

```bash
# Create validation dataset
mkdir -p input/validation/{pdfs,docx,html,mixed}

# Add samples
cp sample_*.pdf input/validation/pdfs/
cp sample_*.docx input/validation/docx/
cp sample_*.html input/validation/html/
cp sample_*.* input/validation/mixed/

# Run validation
rtk scripts/convert_batch.sh input/validation --profile ai-ready --embed
```

## Validation Checklist

### Pre-Production

- [ ] All format types tested
- [ ] Success rate > 90%
- [ ] Duplicate detection working
- [ ] Embeddings generated
- [ ] Query latency < 500ms (top 10)
- [ ] Hybrid scores > 0.60 average
- [ ] Context packs generate without error
- [ ] No database corruption
- [ ] Error messages are descriptive
- [ ] Logs are comprehensive

### Ingestion Analytics

```bash
# Generate final report
rtk python3 << 'EOF'
from pathlib import Path
from scripts.ingestion_analytics import IngestionAnalyzer

analyzer = IngestionAnalyzer(Path("output/index.db"))
analytics = analyzer.analyze_current_state()

report = analyzer.generate_report(analytics)
print(report)

analyzer.export_analytics(analytics, Path("logs/final_analytics.json"))
analyzer.close()
EOF
```

## Troubleshooting

### Issue: Files not ingesting

```bash
# Check error logs
rtk tail -f logs/conversion_report.md

# Inspect failed file entry
rtk sqlite3 output/index.db \
  "SELECT filename, status, notes FROM files WHERE status != 'success' LIMIT 10"
```

### Issue: Low retrieval scores

```bash
# Verify embeddings are generated
rtk sqlite3 output/index.db \
  "SELECT COUNT(*) FROM embeddings WHERE vector_blob IS NOT NULL"

# Rerun with embeddings
rtk python3 scripts/convert.py input output --profile ai-ready --embed --force
```

### Issue: High duplicate ratio

```bash
# Inspect duplicates
rtk sqlite3 output/index.db \
  "SELECT f1.filename, f2.filename FROM duplicate_relationships dr
   JOIN files f1 ON dr.file_id = f1.file_id
   JOIN files f2 ON dr.duplicate_of_file_id = f2.file_id LIMIT 10"

# May be expected for datasets with versioning
```

### Issue: Memory errors with large files

```bash
# Process with reduced chunk size
rtk python3 scripts/convert.py input output --chunk-size 800

# Or process files individually
rtk for file in input/*.pdf; do
  rtk scripts/convert_one.sh "$file"
rtk done
```

## Performance Baselines

Expected performance on modest hardware (8GB RAM, SSD):

| Operation | Time | Notes |
|-----------|------|-------|
| Ingest 100 files | 2-5 min | With embedding |
| Search (hybrid) | 100-500ms | Top 10 results |
| Generate context pack | 50-200ms | For 20 chunks |
| Benchmark (10 queries) | 2-5 min | Full analysis |

## Output Artifacts

Validation produces:

```
logs/
  conversion_report.md          # Ingestion summary
  analytics.json                # File/chunk statistics
  benchmark_results.json        # Quality metrics
  context_pack_summary.json     # Pack generation results
  final_analytics.json          # Complete analytics

exports/
  {query_1}.md                  # Sample context pack
  {query_1}.json                # JSON format
  {query_1}.jsonl               # JSONL format
  {query_1}_metadata.json       # Pack metadata
```

## Integration with CI/CD

### GitHub Actions Example

```yaml
name: Validate Ingestion

on: [push]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.12
      
      - name: Install dependencies
        run: pip install markitdown sentence-transformers tiktoken streamlit pandas

      - name: Run validation
        run: |
          rtk scripts/convert_batch.sh input/samples --profile ai-ready --embed
          rtk python3 tests/validate.py

      - name: Generate report
        run: rtk python3 tests/generate_report.py
        if: always()

      - name: Upload artifacts
        uses: actions/upload-artifact@v2
        with:
          name: validation-results
          path: logs/
```

## See Also

- [INGESTION_PIPELINE.md](INGESTION_PIPELINE.md) - Pipeline details
- [RETRIEVAL_QUALITY.md](RETRIEVAL_QUALITY.md) - Quality metrics
- [CONTEXT_PACKS.md](CONTEXT_PACKS.md) - Context pack guide
- README.md - Quick start
