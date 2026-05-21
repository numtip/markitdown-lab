# Operational Monitoring & Health Dashboard

## Overview

Comprehensive monitoring framework for production MarkItDown Lab:
- Real-time component health tracking
- Performance drift detection
- Anomaly detection
- Operational dashboards
- Alert generation

**Objectives**:
- Detect issues before impact
- Enable proactive optimization
- Support SLA compliance
- Provide operational visibility

## 1. Component Health Monitoring

### Components

**1.1 Ingestion Component**

Health based on:
```
Failure Rate:
├─ 0-5%: HEALTHY (0.95 score)
├─ 5-10%: WARNING (0.60 score)
└─ >10%: CRITICAL (0.30 score)

Processing Latency:
├─ <500ms/file: HEALTHY
├─ 500-1000ms/file: WARNING
└─ >1000ms/file: CRITICAL
```

**Metrics Tracked**:
- Files processed per hour
- Success rate
- Error count by type
- Average processing time
- Peak memory usage

**Alerts**:
- `INGESTION_FAILURE_SPIKE`: >15% failures in 1 hour
- `INGESTION_SLOW`: Average time >800ms/file
- `INGESTION_ERROR_TREND`: Error rate increasing

**1.2 Retrieval Component**

Health based on:
```
Relevance Score:
├─ >0.85: HEALTHY (0.95 score)
├─ 0.80-0.85: WARNING (0.70 score)
└─ <0.80: CRITICAL (0.40 score)

Query Latency:
├─ <150ms: HEALTHY
├─ 150-250ms: WARNING
└─ >250ms: CRITICAL

Coverage:
├─ >80%: HEALTHY
├─ 70-80%: WARNING
└─ <70%: CRITICAL
```

**Baseline Metrics** (from Phase 2 pilot):
```
Average relevance: 0.87
Average latency: 140ms
Average coverage: 78%
```

**Alerts**:
- `RETRIEVAL_DRIFT`: >10% change from baseline
- `RETRIEVAL_SLOW`: Queries taking >250ms
- `LOW_COVERAGE`: <70% query term coverage

**1.3 Database Component**

Health based on:
```
Connectivity:
├─ OK: HEALTHY (0.95 score)
├─ Intermittent: WARNING (0.60 score)
└─ Down: CRITICAL (0.0 score)

Query Performance:
├─ <100ms: HEALTHY
├─ 100-500ms: WARNING
└─ >500ms: CRITICAL

Disk Space:
├─ <80% full: HEALTHY
├─ 80-90%: WARNING
└─ >90%: CRITICAL
```

**Alerts**:
- `DB_CONNECTION_FAILED`: Cannot connect
- `DB_QUERY_SLOW`: Queries >500ms
- `DB_DISK_FULL`: >95% disk usage

**1.4 Embedding Component**

Health based on:
```
Anomaly Count:
├─ 0: HEALTHY (0.95 score)
├─ 1-3: WARNING (0.70 score)
└─ >3: CRITICAL (0.30 score)

Embedding Validity:
├─ 100% valid: HEALTHY
├─ 95-99% valid: WARNING
└─ <95% valid: CRITICAL
```

**Anomalies Tracked**:
- Zero vectors
- NaN values
- Uniform values
- Dimension mismatches

**Alerts**:
- `EMBEDDING_ZERO_VECTORS`: >1% zero vectors
- `EMBEDDING_NAN`: NaN values detected
- `EMBEDDING_UNIFORM`: Suspicious uniform values

### Health Score Calculation

```
component_health = (
    (latency_score * 0.3) +
    (success_rate_score * 0.4) +
    (error_rate_score * 0.3)
)

Range: 0.0 (failed) to 1.0 (perfect)

Status Mapping:
├─ 0.9-1.0: HEALTHY (green)
├─ 0.7-0.9: WARNING (yellow)
├─ 0.5-0.7: DEGRADED (orange)
└─ 0.0-0.5: CRITICAL (red)
```

## 2. Retrieval Performance Drift Detection

### Baseline Establishment

From Phase 2 pilot dataset (87 files, 15 queries):
```
Metric              Baseline    Target
─────────────────────────────────────
Relevance Score     0.87        >0.80
Query Latency       140ms       <200ms
Coverage            78%         >70%
Results/Query       3.2         >2.5
Error Rate          0.3%        <1%
```

### Drift Calculation

```
drift_percentage = |current - baseline| / baseline * 100

Examples:
- Relevance 0.87 → 0.78: 10.3% drift (negative)
- Latency 140ms → 180ms: 28.6% drift (negative)
- Coverage 78% → 85%: 8.9% drift (positive)
```

### Drift Classification

| Drift % | Direction | Severity | Action |
|---------|-----------|----------|--------|
| 0-5% | Either | NONE | Monitor |
| 5-10% | Positive | INFO | Log improvement |
| 5-10% | Negative | WARNING | Investigate |
| 10-20% | Negative | HIGH | Alert + investigate |
| >20% | Negative | CRITICAL | Page on-call |

### Drift Trends

```
Hourly:
├─ Improving: Positive drift over last 3 hours
├─ Degrading: Negative drift over last 3 hours
└─ Stable: <2% variation

Daily:
├─ Trend up: Better than yesterday
├─ Trend down: Worse than yesterday
└─ Neutral: Similar to yesterday

Weekly:
├─ Long-term improvement: Better than last week
├─ Long-term degradation: Worse than last week
└─ Stable: Consistent performance
```

## 3. Embedding Anomaly Detection

### Anomaly Types

**Type 1: Zero Vectors**
```
Vector: [0.0, 0.0, 0.0, ..., 0.0]
Cause: Embedding generation failed, fallback not working
Impact: Semantic search returns garbage results
Action: Regenerate embedding or quarantine chunk
```

**Type 2: NaN Values**
```
Vector: [0.5, NaN, 0.3, NaN, ...]
Cause: Numerical error in embedding model
Impact: Cosine similarity fails, corrupts search
Action: Re-index affected chunks
```

**Type 3: Uniform Values**
```
Vector: [0.5, 0.5, 0.5, ..., 0.5]
Cause: Model bug or lazy initialization
Impact: All chunks appear equally similar
Action: Regenerate, check model
```

**Type 4: Dimension Mismatch**
```
Vector: [0.1, 0.2, ..., 0.8] (64 dims)
Expected: 128 dimensions
Cause: Model update or configuration error
Impact: Cannot compute similarity
Action: Reindex entire database
```

### Detection Algorithm

```python
def scan_embeddings(sample_size=100):
    anomalies = []
    
    for chunk_id, embedding in fetch_sample():
        # Check for zero vector
        if all(x == 0 for x in embedding):
            anomalies.append(("zero_vector", chunk_id, "high"))
        
        # Check for NaN
        if any(x != x for x in embedding):  # NaN self-inequality
            anomalies.append(("nan", chunk_id, "high"))
        
        # Check for uniform values
        if len(set(embedding[:10])) == 1:
            anomalies.append(("uniform", chunk_id, "medium"))
        
        # Check dimension
        if len(embedding) != expected_dims:
            anomalies.append(("dim_mismatch", chunk_id, "critical"))
    
    return anomalies
```

### Remediation

```
Zero Vector:
├─ Regenerate embedding
├─ If still fails: Mark chunk as problematic
└─ Option: Use fallback hash-embedding

NaN:
├─ Force re-embedding with different model
├─ Check for input validation issues
└─ Verify model state

Uniform:
├─ Check model weights
├─ Verify embedding model version
└─ Reindex if widespread

Dimension Mismatch:
├─ Full re-indexing required
├─ Verify model config
└─ Update dimension expectations
```

## 4. Dashboard & Visualization

### Real-Time Dashboard

**4.1 System Health Panel**
```
┌─────────────────────────────────────┐
│ SYSTEM HEALTH                       │
├─────────────────────────────────────┤
│ Overall Status: ●●●●● (95%)        │
│                                     │
│ Ingestion:      ●●●● (85%)  ⚠️     │
│ Retrieval:      ●●●●● (98%)  ✅   │
│ Database:       ●●●●● (99%)  ✅   │
│ Embedding:      ●●●● (92%)   ✅   │
└─────────────────────────────────────┘
```

**4.2 Performance Metrics**
```
┌─────────────────────────────────────┐
│ PERFORMANCE METRICS                 │
├─────────────────────────────────────┤
│ Ingestion Rate:    2,847 files/day  │
│ Retrieval Latency: 142ms (↑2ms)     │
│ Relevance Score:   0.86 (↓0.01)     │
│ Coverage:          76% (↓2%)        │
│ Error Rate:        0.4% (↑0.1%)     │
└─────────────────────────────────────┘
```

**4.3 Alerts Panel**
```
┌─────────────────────────────────────┐
│ ACTIVE ALERTS                       │
├─────────────────────────────────────┤
│ ⚠️  INGESTION_FAILURE_SPIKE         │
│     (8% failure rate, trending ↑)   │
│                                     │
│ ℹ️  RETRIEVAL_DRIFT_WARNING         │
│     (Latency +8%, investigate)      │
│                                     │
│ ✅ All other components normal      │
└─────────────────────────────────────┘
```

**4.4 Trend Graphs**
```
Relevance Score (7-day trend):
1.0 ├──────────────
    │     ╱╲  ╱────
0.8 ├───╱  ╲╱
    │
0.6 ├────────────────
    └────────────────
      Day 1      Day 7

Status: Declining ↓ (from 0.88 to 0.85)
Severity: Medium (within acceptable range)
```

## 5. Monitoring Metrics

### Ingestion Metrics

```
Dimension              Target    Alert Threshold
──────────────────────────────────────────────
Files processed/hour   >500      <300
Success rate          >95%      <90%
Error rate            <5%       >10%
Avg time/file         <100ms    >500ms
Peak memory           <500MB    >800MB
```

### Retrieval Metrics

```
Dimension              Baseline  Alert Threshold
──────────────────────────────────────────────
Relevance score       0.87      <0.80
Query latency         140ms     >250ms
Coverage              78%       <70%
Results/query         3.2       <2.5
Error rate            0.3%      >1%
```

### Database Metrics

```
Dimension              Target    Alert Threshold
──────────────────────────────────────────────
Query latency         <100ms    >500ms
Connection pool       80/100    90/100
Disk usage            <80%      >90%
Index rebuild time    <1h       >2h
Replication lag       <100ms    >500ms
```

### Embedding Metrics

```
Dimension              Target    Alert Threshold
──────────────────────────────────────────────
Zero vectors          0          >1%
NaN values            0          >0
Uniform values        0          >1%
Generation latency    <50ms     >200ms
Cache hit rate        >80%      <60%
```

## 6. Alert Configuration

### Alert Types

**Type 1: Threshold Alerts**
```
Rule: IF ingestion_failure_rate > 10% THEN
Action: Send warning email to ops team
Escalation: If >15% after 30 min, page on-call
```

**Type 2: Anomaly Alerts**
```
Rule: IF drift > 20% from baseline THEN
Action: Investigate drift cause
Escalation: If sustained, page engineering
```

**Type 3: Trend Alerts**
```
Rule: IF degrading_trend > 3 hours THEN
Action: Log and monitor
Escalation: If continues, alert team
```

### Alert Routing

```
CRITICAL (immediate page):
├─ Database down
├─ Ingestion failure rate >25%
├─ Embedding widespread corruption
└─ Security breach detected

HIGH (urgent email):
├─ Ingestion failure rate 10-25%
├─ Retrieval latency >500ms
├─ Significant drift (>20%)
└─ Embedding anomalies detected

MEDIUM (info logging):
├─ Minor performance degradation
├─ Disk space >80%
└─ Query latency elevated

LOW (dashboard only):
├─ Minor variations
├─ Optimization opportunities
└─ Non-critical warnings
```

## 7. SLA Monitoring

### SLA Targets

```
Service Level Agreement
──────────────────────────────
Availability:         99.5%
MTTR (Mean Time To Repair): <4 hours
MTTF (Mean Time To Failure):  >720 hours
Retrieval P99 latency: <300ms
Ingestion success rate: >95%
Data freshness:        <1 hour
```

### SLA Calculation

```
Uptime = (Total Minutes - Downtime Minutes) / Total Minutes * 100

Monthly target: 99.5%
├─ Allowed downtime: ~22 minutes/month
├─ Weekly: ~3 minutes/week
└─ Daily: ~10 seconds/day
```

### Breach Conditions

```
Breach if:
├─ Cumulative downtime >22 minutes/month
├─ Single incident >10 minutes
├─ Success rate <95% for >1 hour
└─ Latency P99 >300ms for >1 hour

Remediation:
├─ Alert on-call immediately
├─ Begin incident response
├─ Post-mortem within 24 hours
└─ SLA credit issued if breached
```

## 8. Operational Dashboards

### Dashboard 1: Executive Overview
```
✅ System Health: HEALTHY (99.5%)
📊 Throughput: 2,847 files/day (↑5%)
⚡ Speed: 142ms avg retrieval (↓2ms)
📈 Quality: 0.86 avg relevance (stable)
```

### Dashboard 2: Operations Center
```
Active Issues: 1 warning
├─ Ingestion slower: 8% over baseline
├─ Cause: Large PDF batch (investigate)
└─ Status: Monitoring

Performance Trends:
├─ Relevance: Stable (7-day)
├─ Latency: Slight increase (↑2%)
├─ Errors: Within normal range
└─ Coverage: Consistent
```

### Dashboard 3: Engineering Deep Dive
```
Ingestion:
├─ 2,847 files processed today
├─ 2,701 successful (94.9%)
├─ 146 errors (5.1%)
└─ Error types: [PDF parsing 60%, Encoding 25%, ...]

Retrieval:
├─ 1,247 queries today
├─ Avg relevance: 0.86
├─ Avg latency: 142ms
├─ Top query: "database status" (184 queries)

Embeddings:
├─ Vectors generated: 2,847
├─ Anomalies: 0
├─ Generation time: 50ms avg
└─ Cache hit rate: 87%
```

## 9. Runbooks

### Incident: High Ingestion Failure Rate

```
Detection: Ingestion failure rate >10%

Step 1: Verify alert
- Check actual error rate
- Identify error types
- Find recent changes

Step 2: Assess impact
- How many files affected?
- Which document types?
- Retrieval quality impacted?

Step 3: Triage
- IF parse errors: Check PDF library version
- IF encoding: Validate input character sets
- IF timeout: Check file sizes

Step 4: Remediate
- Restart ingestion service
- Reprocess failed files
- Update error handling

Step 5: Prevent
- Add input validation
- Increase file size limits
- Enable debug logging
```

### Incident: Retrieval Latency Spike

```
Detection: Query latency >250ms for >5 minutes

Step 1: Diagnose
- Check database query time
- Verify embedding cache
- Monitor system resources

Step 2: Isolate
- Run slow query analysis
- Check index health
- Verify embeddings valid

Step 3: Remediate
- Clear embedding cache
- Rebuild indexes if needed
- Optimize slow queries

Step 4: Follow-up
- Review query patterns
- Identify optimization opportunities
- Update baselines if appropriate
```

## 10. API Reference

### DashboardHealthMonitor

```python
from scripts.operational_monitoring import DashboardHealthMonitor

monitor = DashboardHealthMonitor(Path("output/index.db"))

# Get overall health
health = monitor.get_overall_health()
print(health["overall_status"])       # "healthy"
print(health["overall_health_score"]) # 0.95

# Check individual components
ingestion = monitor.check_ingestion_health()
print(ingestion.status)  # "warning"

retrieval = monitor.check_retrieval_health()
print(retrieval.value)   # 0.90

# Export metrics
export_health_report(health, output_path)
```

### IngestionMonitor

```python
monitor = IngestionMonitor(db_path)

# Record metrics
monitor.record_ingestion(
    files_attempted=100,
    files_successful=95,
    files_failed=5,
    avg_time_ms=120,
)

# Get historical metrics
metrics = monitor.get_ingestion_metrics(hours=24)
for m in metrics:
    print(f"{m.timestamp}: {m.failure_rate*100:.1f}% failed")
```

### RetrievalDriftDetector

```python
detector = RetrievalDriftDetector(db_path)

current = {"relevance": 0.82, "latency_ms": 180}
drifts = detector.detect_drift(current)

for drift in drifts:
    print(f"{drift.metric}: {drift.drift_percentage:.1f}% ({drift.trend})")
```
