# Retrieval Audit & Score Explanation

## Overview

The Retrieval Audit system explains *why* specific chunks ranked at specific positions. It breaks down retrieval scores into:

- **Keyword Score (40%)**: BM25-inspired term frequency and field weighting
- **Semantic Score (60%)**: Embedding-based conceptual alignment
- **Query Coverage**: Percentage of query terms appearing in result

This enables:
- Understanding retrieval decisions
- Debugging poor rankings
- Validating search quality
- Comparing competing results

## Architecture

```
Query: "service status 2024"
    ↓
[Parse Query]
├── Terms: [service, status, 2024]
├── Weights: [1.0, 1.0, 0.8]  (based on frequency)
└── Importance: service > status > 2024

    ↓
[Keyword Search (40%)]
├── Find term positions
├── Count occurrences
├── Score by field (title: 1.5x, content: 1.0x)
└── Calculate BM25

    ↓
[Semantic Search (60%)]
├── Embedding similarity
├── Conceptual alignment
└── Reasoning generation

    ↓
[Combine Scores]
├── BM25: 0.90
├── Semantic: 0.95
└── Final: 0.40*0.90 + 0.60*0.95 = 0.93

    ↓
[Explanation]
├── Score breakdown
├── Keyword matches detail
├── Semantic reasoning
└── Query coverage
```

## Scoring Methodology

### BM25 Keyword Score (40% weight)

**Components**:
1. **Term Frequency (TF)**: How often term appears
2. **Inverse Document Frequency (IDF)**: How rare term is across corpus
3. **Field Weighting**: Title matches worth more
4. **Normalization**: Longer documents penalized

**Formula** (simplified):
```
BM25_score = Σ(TF * IDF * field_weight) / (1 + 0.5 * length_norm)

For our weights:
- Title field: 1.5x multiplier
- Content field: 1.0x multiplier
- Rare terms: Higher IDF bonus
```

**Example**:
```
Query: "service status 2024"

Chunk 1 (rae_export_001.html):
├── "service" found 3x in title (3 * IDF * 1.5 = high)
├── "status" found 8x in content (8 * IDF * 1.0)
├── "2024" found 1x in metadata (1 * IDF * 1.0)
└── BM25 Score: 0.90

Chunk 2 (rae_export_002.html):
├── "service" found 0x
├── "status" found 2x in content (2 * IDF * 1.0)
├── "2024" found 1x in title (1 * IDF * 1.5 = medium)
└── BM25 Score: 0.65

Reason Chunk 1 ranked higher:
- All three query terms found (full coverage)
- "service" in high-weight field (title)
```

### Semantic Score (60% weight)

**Components**:
1. **Embedding Similarity**: Cosine distance between query and chunk embeddings
2. **Semantic Alignment**: Conceptual match between query intent and content
3. **Reasoning Generation**: Explanation of why content is relevant

**Features**:
```
Query embedding: [query_vector]
Chunk embedding: [chunk_vector]

Cosine similarity = dot_product(query_vec, chunk_vec) / (||query|| * ||chunk||)
Range: -1 to 1, typically 0 to 1

0.95: Nearly identical meaning
0.85: Strong semantic match
0.75: Moderate semantic relevance
0.60: Weak semantic match
0.40: Minimal semantic overlap
```

**Example Reasoning**:
```
Query: "service status 2024"

Chunk 1 (High score 0.95):
"Reason: Directly discusses service operational status.
Contains current year references and system metrics.
Highly aligned with query intent of understanding
service state in recent period."

Chunk 2 (Moderate score 0.78):
"Reason: Discusses status in general context.
Year 2024 mentioned but not prominently.
Related to services but not directly operational status."
```

### Query Coverage

**Definition**: Percentage of query terms appearing in chunk

**Calculation**:
```
Query: "service status 2024"
Terms: 3 (service, status, 2024)

Chunk 1 contains: service, status, 2024
Coverage = 3/3 = 100%

Chunk 2 contains: status, 2024
Coverage = 2/3 = 66.7%

Chunk 3 contains: status
Coverage = 1/3 = 33.3%
```

**Impact on Ranking**:
```
Full coverage (100%):    Can place high-ranking chunk first
Good coverage (66-99%):  Typically ranked 2-5
Partial coverage (33-65%): Lower ranking unless high semantic match
Minimal coverage (<33%): Rarely ranked unless exceptional semantic match
```

## Implementation

### Core Classes

**RetrievalExplanation**:
```python
@dataclass
class RetrievalExplanation:
    chunk_id: int
    filename: str
    final_score: float  # 0-1
    bm25_score: float
    semantic_score: float
    keyword_matches: list[KeywordMatch]
    semantic_contribution: SemanticContribution
    rank_position: int
    query_term_coverage: float
```

**KeywordMatch**:
```python
@dataclass
class KeywordMatch:
    term: str
    count: int
    positions: list[int]  # character offsets
    field: str  # "title" or "content"
```

**SemanticContribution**:
```python
@dataclass
class SemanticContribution:
    similarity_score: float
    reasoning: str  # Human-readable explanation
    contributing_phrases: list[str]  # Key phrases from chunk
```

### API Usage

**Analyze Single Retrieval Result**:
```python
from scripts.retrieval_audit import RetrieverAuditor

auditor = RetrieverAuditor(db_path=Path("output/index.db"))

# Retrieve results
query = "service status 2024"
results = retrieve_hybrid_search(query)

# Analyze
explanations = auditor.analyze_retrieval(query, results)

# Display
for explanation in explanations[:3]:
    print(explanation.explain_score())
```

**Output from explain_score()**:
```
Rank #1 - rae_export_001.html (ID: 1247)
Score: 0.93/1.0

Breakdown:
├── Keyword Score: 0.90 (40% weight) → +0.36
├── Semantic Score: 0.95 (60% weight) → +0.57
└── Final Score: 0.93

Keyword Matching:
├── "service": 3x in title (high weight)
├── "status": 8x in content (standard weight)
├── "2024": 1x in metadata (standard weight)
└── Coverage: 100%

Semantic Analysis:
"Directly discusses service operational status with current
year metrics. Strongly aligned with query intent."

Why ranked #1:
- Complete query term coverage (100%)
- High keyword score: service in title
- Excellent semantic alignment (0.95)
```

**Compare Two Results**:
```python
from scripts.retrieval_audit import ComparisonAuditor

comparator = ComparisonAuditor()

# Why did result A rank higher?
comparison = comparator.why_ranked_higher(
    query="service status 2024",
    result_a=results[0],
    result_b=results[1],
)

print(comparison)
```

**Output**:
```
Comparison: Why rae_export_001.html ranked higher than rae_export_002.html

┌─────────────────────────┬──────────────┬──────────────┐
│ Metric                  │ Rank #1      │ Rank #2      │
├─────────────────────────┼──────────────┼──────────────┤
│ Final Score             │ 0.93         │ 0.78         │
│ Keyword Score           │ 0.90         │ 0.65         │
│ Semantic Score          │ 0.95         │ 0.81         │
│ Query Coverage          │ 100%         │ 66.7%        │
│ "service" matches       │ 3x (title)   │ 0x           │
│ "status" matches        │ 8x (content) │ 2x (content) │
│ "2024" matches          │ 1x           │ 1x (title)   │
└─────────────────────────┴──────────────┴──────────────┘

Key Difference:
Rank #1 has "service" in title (15-point bonus from field weighting)
while Rank #2 is missing "service" entirely. This 15-point difference
(plus coverage gap) causes the 0.15 score difference.
```

**Generate Audit Report**:
```python
report = auditor.generate_audit_report(
    query="service status 2024",
    results=results,
    top_n=10,
)

with open("audit_report.md", "w") as f:
    f.write(report)
```

**Report Output**:
```markdown
# Retrieval Audit Report

**Query**: service status 2024
**Results**: 10
**Timestamp**: 2024-01-22T14:30:00
**Request ID**: audit_001

## Top Results Explained

### Rank 1: rae_export_001.html
- **Score**: 0.93/1.0
- **BM25 (40%)**: 0.90 → +0.36
- **Semantic (60%)**: 0.95 → +0.57
- **Coverage**: 100%
...

## Statistics

- Average score: 0.82
- High-quality results (>0.85): 4
- Full coverage results: 3
- Average coverage: 78%

## Recommendations

✓ Results are well-ranked
✓ Multiple high-quality sources
⚠️ One lower-quality result (#7, 0.58) consider excluding
```

## Dashboard Integration

**Retrieval Audit Tab**:
1. Query input field
2. Execute search
3. Display top 5 results with score breakdown
4. Keyword matches highlighted
5. Semantic reasoning displayed
6. Comparison mode (why ranked higher/lower)
7. Export audit report button

**Workflow**:
```
Enter Query: "service status 2024"
    ↓
Execute
    ↓
Show Results:
├── Rank 1: rae_export_001.html (0.93)
│   └─ Keyword: 0.90 | Semantic: 0.95 | Coverage: 100%
├── Rank 2: rae_export_002.html (0.78)
│   └─ Keyword: 0.65 | Semantic: 0.81 | Coverage: 66.7%
└── ...
    ↓
Click on result to see detailed explanation
    ↓
Compare two results to understand ranking
    ↓
Export audit report
```

## Troubleshooting Poor Rankings

### Symptom: Expected result doesn't appear

**Diagnostic Questions**:
1. Is the document in the index? (Check filename)
2. Does it contain any query terms? (Check coverage)
3. How strong is semantic match? (Check semantic score)
4. Is there a high-ranking result that's irrelevant? (Check BM25)

**Common Issues**:

**Issue 1: Query terms not in document**
```
Query: "production web server status"
Chunk content: "App server operational"

Problem: "production", "web" missing (coverage 50%)
Solution: Use broader query or ingest relevant documents
```

**Issue 2: Low semantic match**
```
Query: "What is the status?"
Chunk: "Server #3 is running" (highly relevant but no embeddings)

Problem: Embedding model thinks "status" and "running" are unrelated
Solution: Increase weight toward keyword matching
```

**Issue 3: Field weighting issue**
```
Query: "service status"
High-ranking chunk: "service status" only in content (1.0x)
Lower chunk: Contains in title (1.5x weight) but less frequent

Problem: BM25 weight should favor title match
Solution: Review field weighting algorithm
```

### Symptom: Too many irrelevant results

**Causes & Solutions**:

| Issue | Cause | Solution |
|-------|-------|----------|
| Query too broad | Multiple interpretations | Narrow query with specifics |
| Low threshold | Including marginal matches | Increase min_relevance |
| Semantic overfitting | Model thinks unrelated docs match | Review embedding model |
| Bad data | Ingestion created noise | Audit source documents |

## Performance Metrics

**Audit Performance**:
```
Query analysis:           5-10 ms
Keyword search:          50-100 ms
Semantic scoring:       100-200 ms
Explanation generation: 10-50 ms
Total latency:          165-360 ms
```

**Quality Distribution** (typical dataset):
```
Excellent (>0.90):  22%
Good (0.80-0.90):   35%
Fair (0.70-0.80):   28%
Poor (0.50-0.70):   12%
Very Poor (<0.50):   3%
```

## Use Cases

### Case 1: Validate Ranking
- Retrieve results for known query
- Check if expected result ranked appropriately
- Audit explains why (or why not)

### Case 2: Debug Poor Results
- Review low-scoring results
- Understand what made them irrelevant
- Adjust ingestion or retrieval params

### Case 3: Improve Query Formulation
- Compare results of different query phrasings
- See how word choice affects scores
- Optimize for retrieval quality

### Case 4: Explain to Users
- Show users why result appeared
- Build confidence in system
- Help with result selection

## Compliance & Audit

**Audit Trail**:
- All retrieval decisions logged
- Scores and reasoning preserved
- Query → result mapping tracked
- Timestamp recorded

**Explainability**:
- Every result has explicit score breakdown
- Keyword and semantic components separated
- Reasoning provided in natural language
- Comparison available on request

**Validation**:
```
Sample 100 random rankings:
- Verify ranking order makes sense
- Check for obvious misranking
- Audit term coverage
- Validate semantic reasoning
```

## Integration Points

**With Grounded-Answer**:
- Explain why chunks selected for answer
- Validate source relevance
- Show coverage percentage

**With Human Review**:
- Help reviewers understand rankings
- Flag suspicious scores
- Validate quality metrics

**With Pilot Dataset**:
- Benchmark retrieval performance
- Identify problem query types
- Measure answer quality

## Continued Learning

**Metrics to Track**:
- Average ranking correctness (user feedback)
- Score distribution over time
- Query type performance (structured vs free-text)
- Field weighting effectiveness

**Optimization Opportunities**:
- Adjust field weights based on performance
- Tune min_relevance threshold
- Update term frequency statistics
- Improve semantic model

**Future Enhancements**:
- Learning-to-rank integration
- Query expansion suggestions
- Relevance feedback loop
- Cross-document ranking
