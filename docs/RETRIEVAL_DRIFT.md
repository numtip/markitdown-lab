# Retrieval Drift Detection & Monitoring

## Overview

Framework for detecting and managing retrieval drift:
- Embedding aging (older embeddings drift from current)
- Duplicate cluster drift (duplicates becoming inconsistent)
- Retrieval inconsistency (same query, different results)
- Context dilution (growing corpus confuses ranking)

**Goal**: Catch retrieval degradation early before users notice.

---

## 1. Embedding Aging

### What is Embedding Aging?

Embeddings created when content was fresh may become less representative as:
- Language in corpus evolves
- New documents with similar meanings added
- Embedding model versions change
- Statistical distributions shift

### Aging Categories

```
Category        Days Since Ingestion    Status           Action
────────────────────────────────────────────────────────────
FRESH           0-1 days                Baseline         Monitor
STABLE          1-7 days                Good quality     No action
AGING           7-30 days               Possibly drifted Monitor
STALE           >30 days                Likely drifted   Consider reindex
```

### Measuring Embedding Degradation

```python
from scripts.retrieval_drift_monitoring import EmbeddingAgingTracker

tracker = EmbeddingAgingTracker(db_path)

# Calculate degradation
metrics = tracker.calculate_degradation(
    chunk_id=123,
    ingestion_date="2026-05-15",
    baseline_similarity=0.95,      # Similarity when fresh
    current_similarity=0.87        # Similarity now (20 days later)
)

# Results:
# age_category: "aging"
# current_age_days: 20
# degradation_rate: 0.004 per day (0.4% daily loss)
# Status: Acceptable but monitor
```

### Degradation Thresholds

```
Age Category      Acceptable Loss    Alert Threshold    Action
──────────────────────────────────────────────────────────────
Fresh (0-1d)      N/A                N/A                Monitor
Stable (1-7d)     <3%                >5%                Alert
Aging (7-30d)     <5%                >10%               Investigate
Stale (>30d)      <10%               >15%               Consider reindex
```

### Aging Summary

```python
# Get aging report
summary = tracker.get_aging_summary()
# {
#     "fresh": {"count": 500, "avg_degradation_rate": 0.0, "avg_similarity": 0.98},
#     "stable": {"count": 1200, "avg_degradation_rate": 0.001, "avg_similarity": 0.96},
#     "aging": {"count": 800, "avg_degradation_rate": 0.003, "avg_similarity": 0.91},
#     "stale": {"count": 150, "avg_degradation_rate": 0.007, "avg_similarity": 0.85}
# }

# Interpretation:
# - Fresh/stable: 42% of corpus (good)
# - Aging: 27% of corpus (needs monitoring)
# - Stale: 5% of corpus (consider reindex)
```

---

## 2. Duplicate Cluster Drift

### What is Cluster Drift?

Over time, duplicate documents may become:
- Less similar to each other
- Contaminated with non-duplicates
- Separated into distinct clusters

This degrades deduplication quality.

### Cluster Cohesion

```python
from scripts.retrieval_drift_monitoring import DuplicateClusterDriftTracker

tracker = DuplicateClusterDriftTracker(db_path)

# Detect cluster separation
drift = tracker.detect_cluster_separation(
    cluster_id="dup_cluster_42",
    member_count=8,
    ingestion_span_days=45,        # First to last member ingested
    avg_similarity=0.72,           # Avg similarity within cluster
    contamination_pct=12.0         # % non-duplicates included
)

# Results:
# cohesion_trend: -0.05 (drifting apart)
# Recommendation: Review cluster membership
```

### Cluster Quality Indicators

```
Metric                  Healthy     Warning     Critical
─────────────────────────────────────────────────────────
Avg internal similarity >0.85       0.70-0.85   <0.70
External contamination  <5%         5-15%       >15%
Member count variance   <20%        20-40%      >40%
Cohesion trend          Stable      Slight drift Rapid separation
```

### Cluster Drift Remediation

**When cohesion <0.7**:
```
Step 1: Review cluster members
├─ Identify non-duplicates
└─ Remove contaminating items

Step 2: Recalculate cluster similarities
├─ Verify remaining members are similar
└─ Consider member relocation

Step 3: Monitor new ingestion
├─ Ensure new duplicates added to correct cluster
└─ Verify contamination stays <5%
```

---

## 3. Retrieval Inconsistency

### What is Inconsistency?

Running the same query multiple times returns different results:
- Top result changes
- Rankings shift
- Some results appear/disappear

Indicates index instability or ranking non-determinism.

### Measuring Inconsistency

```python
from scripts.retrieval_drift_monitoring import RetrievalInconsistencyDetector

detector = RetrievalInconsistencyDetector(db_path)

# Test retrieval consistency
test_retrievals = [
    [123, 456, 789],  # Run 1 results (chunk IDs)
    [123, 789, 456],  # Run 2 (order changed)
    [456, 123, 789],  # Run 3 (top changed!)
    [123, 456, 789]   # Run 4 (back to run 1)
]

metrics = detector.detect_inconsistency(
    query_id="test_001",
    query_text="database performance",
    test_retrievals=test_retrievals
)

# Results:
# retrieval_variance: 2.4 (avg position change)
# top_result_stability: 0.50 (top result changed 50% of time)
# Status: CONCERNING - should be >0.95
```

### Inconsistency Thresholds

```
Metric                      Acceptable    Warning      Critical
────────────────────────────────────────────────────────
Top result stability        >0.95         0.85-0.95    <0.85
Position variance           <0.5          0.5-1.0      >1.0
Retrieval variance          <0.3          0.3-0.8      >0.8
```

### Root Causes of Inconsistency

```
Cause                           Signal                  Fix
──────────────────────────────────────────────────────────
Floating point differences      Top position only       Normalize scores
Database locking                Random patterns         Tune DB concurrency
Ranking non-determinism         Multiple changes        Fix random seed
Index corruption                Systematic patterns     Rebuild index
```

---

## 4. Context Dilution

### What is Context Dilution?

As corpus grows, retrieval becomes harder:
- More similar documents (harder to rank best)
- More noise (irrelevant content)
- Ranking becomes ambiguous

Results in degraded relevance without changing queries.

### Measuring Dilution

```python
from scripts.retrieval_drift_monitoring import ContextDilutionMonitor

monitor = ContextDilutionMonitor(db_path)

# Measure impact of corpus growth
metrics = monitor.measure_dilution(
    query_id="dilution_001",
    query_text="database maintenance",
    corpus_size_baseline=10000,     # When query first tested
    corpus_size_current=50000,      # Today's corpus size
    relevance_baseline=0.92,        # Relevance with 10K docs
    relevance_current=0.76          # Relevance with 50K docs
)

# Results:
# corpus_growth_pct: 400% (5x growth)
# relevance_degradation: -0.16 (16% loss)
# Status: SIGNIFICANT DEGRADATION
```

### Dilution Effects

```
Corpus Growth    Typical Relevance Impact    Retrieval Difficulty
─────────────────────────────────────────────────────────────
1x (baseline)    Reference                   Baseline
2x               -3-5%                       Easy (similar to original)
5x               -10-15%                     Moderate (noticeable change)
10x              -20-30%                     Hard (significant challenge)
100x             -50-70%                     Very hard (nearly impossible)
```

### Mitigating Dilution

**Immediate actions**:
```
1. Improve query clarity
   ├─ User provides more specific query
   └─ Result: Reduce scope

2. Boost source signals
   ├─ Increase weight of document type
   ├─ Increase weight of recency
   └─ Result: Better ranking

3. Apply semantic reranking
   ├─ Rerank top 10 by semantic similarity
   └─ Result: Better top result
```

**Medium-term solutions**:
```
1. Archive old/irrelevant content
   ├─ Move stale documents
   └─ Result: Smaller corpus

2. Improve document quality
   ├─ Better titles/summaries
   ├─ Better metadata
   └─ Result: Better ranking signals

3. Add query classification
   ├─ Detect query intent
   ├─ Route to specialized index
   └─ Result: Better results
```

---

## 5. Drift Alerts & Actions

### Alert Severity

```
Severity      Threshold                    Response Time    Escalation
──────────────────────────────────────────────────────────────────────
CRITICAL      >30% degradation             Immediate        Page on-call
SIGNIFICANT   15-30% degradation           4 hours          Alert team
MODERATE      5-15% degradation            24 hours         Track
MINOR         <5% degradation              Weekly review     Monitor
```

### Creating Alerts

```python
from scripts.retrieval_drift_monitoring import RetrievalDriftAlertEngine

alerts = RetrievalDriftAlertEngine(db_path)

# Generate alert for detected drift
alert = alerts.generate_alert(
    drift_type="context_dilution",
    severity="significant",
    affected_items=5000,           # # queries affected
    impact="Relevance degraded 16% with corpus growth",
    action="Implement semantic reranking for top results"
)

# Alert created with:
# urgency: "high"
# Alert sent to: Engineering team
```

### Typical Alert Response

```
Alert: "Embedding aging detected in 150 stale chunks"

Immediate (15 min):
  ├─ Verify alert accuracy
  └─ Determine impact scope

Short-term (4 hours):
  ├─ Assess reindexing cost/benefit
  ├─ Plan reindexing window
  └─ Notify stakeholders

Action (24 hours):
  ├─ Reindex stale embeddings
  ├─ Verify improvement
  └─ Monitor for recurrence
```

---

## 6. Real-World Drift Scenarios

### Scenario 1: Embedding Aging

```
Timeline:
├─ May 1: Ingest 1000 Thai documents (embeddings fresh)
├─ June 1: Baseline check (avg similarity: 0.96)
└─ July 1: Check again (avg similarity: 0.87)

Analysis:
├─ Degradation: 9% over 60 days
├─ Rate: 0.15% per day
├─ Root cause: New Thai docs shifted semantic space

Action taken:
├─ Reindex old Thai documents
├─ Verify similarity post-reindex
└─ Monitor for future drift

Result: Similarity restored to 0.95+
```

### Scenario 2: Cluster Drift

```
Timeline:
├─ May: Create duplicate cluster (8 members, 0.92 similarity)
├─ June: Cluster cohesion 0.88 (slight drift)
└─ July: Cluster cohesion 0.71 (significant drift)

Investigation:
├─ Review members
├─ Find: 1 non-duplicate mixed in (explains 8% drop)
├─ Find: 2 newer duplicates drifted linguistically

Action taken:
├─ Remove non-duplicate
├─ Re-cluster newer members
├─ Set up monitoring

Result: Cohesion restored to 0.89
```

### Scenario 3: Context Dilution

```
Timeline:
├─ May: Corpus 10K docs, query relevance 0.92
├─ July: Corpus 50K docs, query relevance 0.76 (16% drop)

Root cause:
├─ Corpus grew 5x
├─ Many similar Thai docs added
├─ Query ambiguity increased

Mitigation attempted:
├─ Improve query: +2% (now 0.78)
├─ Boost document type: +3% (now 0.81)
└─ Semantic reranking: +5% (now 0.86)

Result: Restored to acceptable level (0.86)
```

---

## 7. Monitoring Dashboard

### Hourly Checks

```
Check                           Status      Alert Level
──────────────────────────────────────────────────
Embedding aging                 ✓ Good      None
Cluster cohesion                ✓ Good      None
Retrieval consistency           ⚠️ Warning  Minor
Context dilution                ✓ Good      None

Actions needed: Monitor retrieval consistency
```

### Daily Report

```
Metric                          Status      Trend
─────────────────────────────────────────────
Avg embedding similarity        0.91        ↓ -0.01
Cluster cohesion (avg)          0.87        ↓ -0.02
Retrieval top-result stability  0.92        → Stable
Corpus size                     50K         ↑ +1K
Relevance (test queries)        0.84        ↓ -0.02

Interpretation:
├─ Minor aging in embeddings
├─ Cluster cohesion declining slightly (watch)
├─ Retrieval stable
└─ Context dilution slight due to corpus growth
```

### Weekly Analysis

```
Week 1    Week 2    Week 3    Week 4    Trend
─────────────────────────────────────────
Aging:
0.91      0.90      0.89      0.88      ↓ Declining

Clusters:
0.88      0.87      0.85      0.84      ↓ Declining

Consistency:
0.94      0.93      0.92      0.91      ↓ Declining

Dilution impact:
0.86      0.85      0.84      0.83      ↓ Declining

Summary:
├─ All metrics showing gradual decline
├─ No immediate crisis
├─ Recommend proactive reindexing Week 5
└─ Implement semantic reranking
```

---

## 8. Reindexing Strategy

### When to Reindex

```
Trigger                         Threshold       Action
────────────────────────────────────────────────────
Embedding degradation           >10%            Reindex
Cluster contamination           >10%            Reindex
Retrieval inconsistency         >0.15%          Investigate
Relevance decline               >5%             Monitor + plan
```

### Reindexing Process

```
Step 1: Assess impact
  ├─ How many embeddings affected?
  ├─ Estimated improvement?
  └─ Decision: Proceed?

Step 2: Plan window
  ├─ Schedule low-traffic time
  ├─ Notify users
  └─ Prepare rollback plan

Step 3: Execute reindexing
  ├─ Recompute embeddings
  ├─ Update similarity scores
  └─ Verify improvement

Step 4: Validate
  ├─ Test queries
  ├─ Check metrics
  └─ Confirm improvement

Step 5: Monitor
  ├─ Watch for new drift
  ├─ Adjust parameters if needed
  └─ Plan next reindex
```

### Reindexing Cost

```
Scenario                    Time        Resources   Impact
──────────────────────────────────────────────────
Small (1-5% of corpus)      2-4 hours   Standard    Low
Medium (5-25% of corpus)    8-12 hours  Dedicated   Medium
Large (25-100% of corpus)   24-48 hours Full       High
```

---

## 9. Drift Monitoring API Reference

### EmbeddingAgingTracker

```python
# Calculate degradation
metrics = tracker.calculate_degradation(
    chunk_id: int,
    ingestion_date: str,
    baseline_similarity: float,
    current_similarity: float
) → EmbeddingAgingMetrics

# Get summary
summary = tracker.get_aging_summary() → Dict
```

### DuplicateClusterDriftTracker

```python
# Detect cluster separation
drift = tracker.detect_cluster_separation(
    cluster_id: str,
    member_count: int,
    ingestion_span_days: int,
    avg_similarity: float,
    contamination_pct: float
) → Optional[DuplicateClusterDrift]
```

### RetrievalInconsistencyDetector

```python
# Detect inconsistency
metrics = detector.detect_inconsistency(
    query_id: str,
    query_text: str,
    test_retrievals: List[List[int]]
) → RetrieverInconsistency
```

### ContextDilutionMonitor

```python
# Measure dilution
metrics = monitor.measure_dilution(
    query_id: str,
    query_text: str,
    corpus_size_baseline: int,
    corpus_size_current: int,
    relevance_baseline: float,
    relevance_current: float
) → ContextDilutionMetrics
```

### RetrievalDriftAlertEngine

```python
# Generate alert
alert = alerts.generate_alert(
    drift_type: str,
    severity: str,
    affected_items: int,
    impact: str,
    action: str
) → RetrievalDriftAlert
```

---

**End of Retrieval Drift Detection & Monitoring**
