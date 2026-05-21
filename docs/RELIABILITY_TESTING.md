# Reliability Testing Framework

## Overview

Comprehensive resilience and edge-case testing for production reliability:
- 24-hour stability cycles with drift detection
- Database growth patterns under load
- Memory usage tracking for leak detection
- Embedding consistency verification
- Performance baseline tracking

**Objective**: Ensure system remains stable, performant, and correct under real-world stress and edge cases.

## 1. Stability Testing: 24-Hour Cycles

### Purpose

Continuous 24-hour test runs measure stability over extended operation:
- Memory usage trends
- Performance degradation patterns
- Database growth rates
- Embedding consistency
- Error accumulation

### Test Metrics

**Memory Tracking**:
```
Sample interval: Every 1 minute
Metrics tracked:
├─ RSS (resident set size)
├─ VMS (virtual memory)
├─ Memory percentage
└─ Child process count

Trend Analysis:
├─ Stable: <1% growth/hour
├─ Increasing: 1-5% growth/hour
├─ Fluctuating: >30% variance
└─ Critical: >10% growth/hour
```

**Performance Monitoring**:
```
Metrics:
├─ Ingestion rate (files/sec)
├─ Retrieval latency (ms)
├─ Database query latency (ms)
├─ Chunk size distribution
└─ Results per query

Baseline (from Phase 3):
├─ Ingestion: 10 files/sec
├─ Retrieval latency: 150ms
├─ DB query: 50ms
└─ Coverage: 78%

Drift threshold: >10% deviation triggers investigation
```

**Database Growth**:
```
Tracked Metrics:
├─ Total files
├─ Total chunks
├─ Physical database size
├─ Average chunk size
├─ Duplicate count
└─ Storage efficiency

Expected Growth (24h):
├─ 500-1000 files
├─ 5000-10000 chunks
├─ 100-200 MB database growth
└─ 5-10% duplicates
```

**Embedding Consistency**:
```
Verification Points:
├─ Embedding hash consistency
├─ Zero vector detection
├─ NaN value detection
├─ Dimension mismatches
└─ Anomaly flags

Action Thresholds:
├─ Any zero vectors: Investigate
├─ >5 NaN values: Stop and check
├─ Dimension mismatch: Full reindex
└─ >10 anomalies: Failure
```

### Test Procedure

```
1. Initialize baseline snapshot
   ├─ Memory state
   ├─ Database state
   ├─ Performance metrics
   └─ Embedding sample

2. Run continuous cycles (24 hours)
   ├─ Ingest 20 files/hour (consistent load)
   ├─ Execute 30 queries/hour
   ├─ Sample memory every 1 minute
   ├─ Sample performance every 30 minutes
   ├─ Verify embeddings hourly
   └─ Record errors

3. Monitor for issues
   ├─ Memory growth >10%/hour → investigate
   ├─ Latency increase >30% → tune
   ├─ Error rate >1% → fail
   ├─ Embedding anomalies → alert
   └─ Database file growth abnormal → investigate

4. Complete analysis
   ├─ Trend calculation
   ├─ Drift detection
   ├─ Anomaly summary
   ├─ Growth projections
   └─ Findings report
```

### Findings Interpretation

**Example: Memory Trend Analysis**
```
Data: 24-hour memory samples
├─ Start: 250 MB
├─ Peak: 420 MB
├─ End: 380 MB
├─ Avg: 310 MB
├─ Growth rate: +0.43 MB/hour

Interpretation:
├─ Stable trend overall ✅
├─ Peak likely GC spike
├─ No runaway growth
└─ Acceptable for production
```

**Example: Performance Drift**
```
Metric: Retrieval latency
├─ Baseline: 140ms
├─ Hour 12: 145ms (+3.6%)
├─ Hour 24: 152ms (+8.6%)
├─ Trend: Slight degradation

Action:
├─ Monitor next 24h
├─ <10% = acceptable
├─ >10% = investigate causes
```

## 2. Database Growth Analysis

### Growth Patterns

**Expected vs Observed**:
```
Metric          Expected/24h   Indicator
─────────────────────────────────────────
Files added     500-1000       Linear growth
Chunks added    5000-10000     Linear
DB size growth  100-200 MB     Linear
Duplicates      50-100         5-10% ratio

Anomaly Patterns:
├─ Exponential growth: Likely duplicate loop
├─ Flat growth: Possible ingestion stall
├─ Shrinking DB: Cache cleanup (OK)
└─ Huge spike: Data explosion (investigate)
```

**Storage Efficiency Trends**:
```
Formula: Logical size / Physical size

Trend interpretation:
├─ Stable or improving: Good compression
├─ Decreasing: Fragmentation accumulating
├─ <0.6: Concerning efficiency loss
└─ >0.8: Excellent compression
```

### Projections

```
If 24-hour growth rate = X MB/day:

Weekly projection:
├─ 7 * X = 7-day growth
├─ Monitor vs. disk capacity
└─ Alert if >80% disk in 7 days

Monthly projection:
├─ 30 * X = monthly growth
├─ Plan storage expansion
└─ Archive old data if needed
```

## 3. Memory Leak Detection

### Detection Indicators

**Growing Memory with No Corresponding Data**:
```
Example: Memory grows 50MB but only 100 chunks added
├─ 50MB / 100 chunks = 500KB per chunk
├─ Baseline: 50KB per chunk
├─ Anomaly: 10x normal size

Action: Profile memory usage, find leak
```

**Memory Freed Patterns**:
```
Healthy pattern:
├─ Grows during ingestion/queries
├─ Drops during GC cycles
├─ Returns near baseline

Leak pattern:
├─ Grows continuously
├─ Little/no drops
├─ Never returns to baseline
```

**Memory Analyzers**:
```python
from scripts.stability_testing import MemoryAnalyzer

analyzer = MemoryAnalyzer(db_path)

# Record samples regularly
analyzer.record_sample()

# Analyze trend
trend, growth_rate = analyzer.get_memory_trend()
# Returns: (STABLE/INCREASING/FLUCTUATING/CRITICAL, % growth)

# Get summary
summary = analyzer.get_summary()
# peak_mb, average_mb, min_mb, growth_rate_percent, trend
```

## 4. Embedding Consistency

### Consistency Checks

**Hash Validation**:
```
For each chunk:
├─ Compute SHA256 of embedding vector
├─ Compare to previous value
├─ Flag if changed unexpectedly

Expected: Same chunks = same embeddings
Changes indicate: Re-embedding or corruption
```

**Anomaly Detection**:
```
Zero vectors (embedding = [0, 0, 0, ...]):
├─ Indicates: Failed embedding generation
├─ Action: Re-index chunk
├─ Priority: High

NaN values (embedding contains NaN):
├─ Indicates: Numerical error in model
├─ Action: Check model state, reindex
├─ Priority: Critical

Uniform values ([0.5, 0.5, 0.5, ...]):
├─ Indicates: Model bug or wrong init
├─ Action: Investigate model, reindex batch
├─ Priority: Medium

Dimension mismatch (expected 384, got 256):
├─ Indicates: Model config changed
├─ Action: Full reindexing required
├─ Priority: Critical
```

**API Usage**:
```python
from scripts.stability_testing import EmbeddingConsistencyChecker

checker = EmbeddingConsistencyChecker(db_path)

# Check individual embedding
result = checker.check_chunk_embedding(chunk_id, embedding_vector)
print(result.anomaly_flags)  # ["zero_vector"] or []
print(result.is_valid)       # True/False

# Get summary of anomalies
summary = checker.get_anomaly_summary()
# {"zero_vector": 5, "nan_values": 0, "uniform_values": 2}
```

## 5. Performance Drift Detection

### Drift Thresholds

```
Metric          Baseline    Alert Threshold   Action
───────────────────────────────────────────────────
Ingestion rate  10 files/s  <9 files/s       Investigate
Retrieval time  150ms       >165ms           Tune
DB query time   50ms        >60ms            Optimize
Coverage        78%         <75%             Review sources
Error rate      <1%         >2%              Fail test
```

### Root Cause Analysis

**Ingestion Slowdown**:
```
Possible causes:
├─ Large document batch (check file sizes)
├─ PDF parsing issues (corrupted PDFs)
├─ Database locks (too many writes)
├─ Network latency (if remote storage)
└─ CPU throttling (system load)

Investigation:
├─ Sample 5 slowest documents
├─ Check error logs
├─ Monitor system resources
└─ Measure I/O performance
```

**Retrieval Latency Increase**:
```
Possible causes:
├─ Growing database size (more chunks to search)
├─ Cache eviction (queries no longer cached)
├─ Index fragmentation
├─ Network latency to embedding service
└─ Query complexity increasing

Investigation:
├─ Measure query breakdown (semantic vs keyword)
├─ Check cache hit rate
├─ Rebuild indexes if needed
└─ Profile query execution
```

## 6. Test API Reference

### StabilityTestRunner

```python
from scripts.stability_testing import StabilityTestRunner

runner = StabilityTestRunner(Path("output/index.db"))

# Start 24-hour test
run = runner.start_test_run(test_id="24h_stability_001")

# During test: sample periodically
for hour in range(24):
    # Record metrics
    runner.memory_analyzer.record_sample()
    runner.performance_detector.record_snapshot(
        ingestion_rate=10.5,
        retrieval_latency=145.0,
        db_latency=52.0
    )
    runner.db_growth_analyzer.record_growth()
    runner.embedding_checker.check_chunk_embedding(chunk_id, embedding)
    
    # Sleep 1 hour

# Complete test with analysis
run = runner.complete_test_run(run)

# Get results
summary = runner.get_test_summary()
print(summary[0]["status"])  # "healthy", "degraded", or "failed"
print(summary[0]["findings"])
```

### Component Analyzers

**MemoryAnalyzer**:
```python
analyzer = MemoryAnalyzer(db_path)
analyzer.record_sample()
trend, growth = analyzer.get_memory_trend()  # (trend_enum, percent)
summary = analyzer.get_summary()  # peak_mb, average_mb, samples, trend
```

**PerformanceDriftDetector**:
```python
detector = PerformanceDriftDetector(db_path, baseline={
    "ingestion_rate": 10.0,
    "retrieval_latency": 150.0,
    "db_query_latency": 50.0,
})
detector.record_snapshot(ingestion_rate, latency, db_latency)
drifts = detector.detect_drift(sensitivity=0.1)  # [{"metric": "...", "drift_percent": X}]
```

**DatabaseGrowthAnalyzer**:
```python
analyzer = DatabaseGrowthAnalyzer(db_path)
snapshot = analyzer.record_growth()  # Current state
growth_rate = analyzer.get_growth_rate()  # files_per_hour, etc.
summary = analyzer.get_summary()  # current_state, growth_rate, projections
```

## 7. Best Practices

### Running 24-Hour Tests

```
1. Choose quiet time window (nights, weekends)
2. Monitor in real-time (don't leave unattended)
3. Document all anomalies
4. Save complete database state before/after
5. Archive logs for analysis
```

### Interpreting Results

```
HEALTHY:
├─ Memory growth <1% per hour
├─ Performance drift <5%
├─ No embedding anomalies
└─ Database grows predictably

ACCEPTABLE:
├─ Memory growth 1-3% per hour
├─ Performance drift 5-10%
├─ <5 embedding anomalies
└─ Database growth reasonable

DEGRADED:
├─ Memory growth 3-10% per hour
├─ Performance drift 10-30%
├─ 5-20 embedding anomalies
├─ Database growth abnormal
└─ Action: Investigate causes

FAILED:
├─ Memory growth >10% per hour
├─ Performance drift >30%
├─ >20 anomalies
├─ Error rate >2%
├─ Database exploding
└─ Action: Stop, investigate, fix
```

## 8. Continuous Monitoring

### Daily Checks

```
├─ Review previous day's drift
├─ Check error logs
├─ Monitor memory trends
├─ Verify embedding consistency
└─ Check database size growth
```

### Weekly Tests

```
Run 24-hour stability test every week
├─ Same time each week for consistency
├─ Compare trend to baseline
├─ Archive results
└─ Investigate any degradation
```

### Monthly Analysis

```
├─ Aggregate 4 weeks of test results
├─ Identify seasonal patterns
├─ Calculate growth projections
├─ Capacity planning
└─ Tuning recommendations
```

---

**End of Reliability Testing Framework**
