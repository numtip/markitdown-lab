# Operational Feedback Loops

## Overview

Real-world feedback integration for continuous improvement:
- Reviewer feedback analytics
- False positive trend tracking
- Retrieval correction workflows
- Audit finding resolution tracking

**Objective**: Create actionable feedback loops that drive system improvements based on real operational data.

## 1. Reviewer Feedback Analytics

### Feedback Collection

**Feedback Types**:
```
Type                    Severity   Frequency     Action
──────────────────────────────────────────────────────
Reviewer rejection      HIGH       1-5%          Investigate
False positive flagged  MEDIUM     3-10%         Track patterns
Unclear/ambiguous       MEDIUM     2-5%          Improve clarity
Citation missing        HIGH       5-15%         Enforce citations
Hallucination detected  CRITICAL   0.5-2%        Alert
```

**Collection Process**:
```
1. Reviewer marks issue during review
2. Feedback recorded with:
   ├─ Chunk ID
   ├─ Feedback type
   ├─ Severity rating
   ├─ Description
   ├─ Suggested fix (if applicable)
   └─ Pattern indicator (systematic or one-off?)

3. Feedback stored in database
4. Automated analysis triggered
```

### Analytics

**Feedback Summary (24-hour)**:
```python
from scripts.operational_feedback_loops import ReviewerFeedbackAnalyzer

analyzer = ReviewerFeedbackAnalyzer(db_path)

# Record feedback
analyzer.record_feedback(
    chunk_id=123,
    reviewer_id="alice",
    feedback_type="hallucination",
    severity="high",
    description="Claims database has 1M records but doc says 100K",
    is_systematic=False
)

# Analyze trends
trends = analyzer.analyze_trends(hours=24)
# {
#     "period_hours": 24,
#     "total_feedback": 47,
#     "by_type": {"hallucination": 3, "citation_error": 12, ...},
#     "by_severity": {"high": 8, "medium": 25, "low": 14},
#     "top_issues": ["citation_error", "false_positive", "unclear"],
#     "systematic_issues": 5
# }
```

**Feedback Trends**:
```
Example: Daily feedback patterns

Day 1: Hallucination: 0
Day 2: Hallucination: 1
Day 3: Hallucination: 2
Day 4: Hallucination: 3  ← Trend appears
Day 5: Hallucination: 4  ← Escalating

Interpretation:
├─ Trend: Increasing hallucinations
├─ Growth rate: +100% per day
├─ Root cause: Unknown (investigate)
└─ Action: Urgent - review LLM prompts
```

**Reviewer Patterns**:
```
Reviewer    Feedback Rate   Type Distribution        Experience
──────────────────────────────────────────────────────────
Alice       2.1%            hallucination (40%)       Expert
Bob         4.7%            false_positive (60%)      Intermediate
Charlie     6.3%            unclear (50%)             Novice

Insight:
├─ Alice: Low rate, high quality feedback
├─ Bob: Higher rate, good at finding FPs
├─ Charlie: Highest rate, perhaps undertrained?

Action: Charlie needs additional training or review support
```

## 2. False Positive Tracking

### False Positive Definition

**What counts as False Positive**:
```
✓ Flagged as problematic, actually acceptable
  └─ Example: "risky" term in normal context

✗ Flagged as safe, actually problematic
  └─ This is "False Negative" (opposite problem)

✗ Flagged and confirmed problematic
  └─ This is "True Positive" (correct)
```

### False Positive Analysis

```python
from scripts.operational_feedback_loops import FalsePositiveTracker

tracker = FalsePositiveTracker(db_path)

# Record false positive
tracker.record_false_positive(
    chunk_id=456,
    flagged_reason="credentials_detected",
    actual_result="password_in_example_code",
    impact="low",
    root_cause="regex_too_broad",
    prevented_by="manual_review"
)

# Get false positive rate
fp_rate = tracker.get_fp_rate()  # 0.023 (2.3%)

# Get high-impact FPs
high_impact = tracker.get_high_impact_fps()

# Get root causes
causes = tracker.get_root_causes()
# {"regex_too_broad": 12, "encoding_issue": 3, "context_miss": 8}
```

### False Positive Patterns

**Pattern 1: Regex Too Broad**
```
Example: Flagging pattern "password=X"
├─ Matches: password="example123" (false positive)
├─ Matches: password="actual_key" (true positive)
├─ FP rate: 60%

Fix: Add more specific context matching
├─ Only flag if 32+ chars after =
├─ Only flag if no "example" or "test" in context
└─ Result: FP rate drops to 5%
```

**Pattern 2: Encoding Artifacts**
```
Example: UTF-8 sequences look like credentials
├─ Thai text: "รหัส1234" (Thai for "password1234")
├─ False flag: Matches "pass\d+" pattern
├─ Issue: Pattern doesn't exclude Thai

Fix:
├─ Add language context
├─ Check character range
└─ Avoid flagging non-Latin text
```

**Pattern 3: Context Miss**
```
Example: Legitimate security discussion
├─ Text: "Never use password='admin' in production"
├─ Flagged: Yes (appears to be real credential)
├─ Actual: Security advice with example

Fix:
├─ Add anti-patterns: "never", "don't", "bad"
├─ Increase context window for evaluation
└─ FP rate drops significantly
```

### False Positive Rate Targets

```
Target: <1% false positive rate

By category:
├─ Credentials: <0.5% FP (important, be strict)
├─ XSS patterns: <2% FP (some false alarms OK)
├─ Malicious markup: <1.5% FP (medium risk)
└─ SQL injection: <1% FP (critical)

Action if exceeded:
├─ Stop production use
├─ Investigate and fix patterns
├─ Test thoroughly before resuming
```

## 3. Retrieval Correction Workflows

### Correction Recording

```python
from scripts.operational_feedback_loops import RetrievalCorrectionTracker

tracker = RetrievalCorrectionTracker(db_path)

# Record correction feedback
tracker.record_correction(
    query="database status",
    returned_chunk_id=567,
    returned_rank=1,  # Was ranked first
    correct_chunk_id=892,
    correct_rank=3,   # Should be third
    reason="wrong_document_type",
    relevance_gap=0.15  # Relevance difference
)
```

### Correction Analysis

**Ranking Errors**:
```
Scenario: Query returns wrong results
├─ Query: "disk space"
├─ Returned #1: Database replication (0.78 similarity)
├─ Correct: Disk usage policy (0.92 similarity)
├─ Gap: 0.14 (significant)

Root Cause Analysis:
├─ Semantic: "disk" appears in wrong document
├─ Keyword: BM25 score misleading
├─ Issue: Query term ambiguity

Fix:
├─ Increase semantic weight for ambiguous queries
├─ Add domain context to embeddings
└─ Test with similar queries
```

**Common Correction Reasons**:
```python
reasons = tracker.get_common_reasons()
# {
#     "wrong_document_type": 23,
#     "temporal_mismatch": 12,
#     "specificity_too_low": 8,
#     "semantic_miss": 6,
#     "keyword_overweight": 4
# }

Insights:
├─ Document type confusion: Biggest issue
├─ Need better type discrimination
└─ Perhaps add document type as ranking factor
```

**Rank Gap Analysis**:
```
Metric: Difference between returned rank and correct rank

Distribution:
├─ Gap = 1 (off by 1 position): 40%
├─ Gap = 2-3: 35%
├─ Gap = 4-5: 15%
├─ Gap > 5: 10%

Threshold: If avg gap > 2.5, investigate tuning
```

### Correction-Driven Tuning

```
Workflow:
1. Collect corrections over 24 hours
2. Identify patterns
3. Propose ranking adjustment
4. Test on historical queries
5. Measure improvement
6. Deploy if better

Example:
├─ Pattern: Document type confused
├─ Adjustment: Increase BM25 weight on "type" field
├─ Test: 847 historical queries
├─ Improvement: 23 corrections → 6 misses (73% reduction)
├─ Deploy: Yes ✅
```

## 4. Audit Finding Resolution Tracking

### Audit Finding Lifecycle

```
Finding Created
  ├─ Severity assessed
  └─ Resolution status: PENDING

In Progress
  ├─ Team assigned
  ├─ Investigation started
  └─ Resolution status: IN_PROGRESS

Resolved
  ├─ Fix applied
  ├─ Testing completed
  ├─ Resolution method documented
  └─ Resolution status: RESOLVED
```

### Resolution Tracking API

```python
from scripts.operational_feedback_loops import AuditResolutionTracker

tracker = AuditResolutionTracker(db_path)

# Record audit finding
resolution = tracker.record_finding(
    finding_description="False positive rate 3.2%, above 1% target"
)

# ... work on fixing ...

# Mark as resolved
resolution = tracker.resolve_finding(
    audit_id=resolution.audit_id,
    method="regex_refinement",
    notes="Added context checking to reduce FP from 3.2% to 0.8%"
)

# Get metrics
resolution_rate = tracker.get_resolution_rate()  # 0.87 (87%)
avg_time = tracker.get_avg_resolution_time()    # 2.3 hours avg
```

### Resolution SLA Monitoring

```
Finding Severity    Target Resolution Time    Alert if Exceeded
────────────────────────────────────────────────────────────
CRITICAL            4 hours                   Page on-call
HIGH                24 hours                  Team notification
MEDIUM              72 hours                  Weekly review
LOW                 1 week                    Monthly review

Example SLA Report:
├─ Critical findings avg: 3.2 hours (PASS ✅)
├─ High findings avg: 18 hours (PASS ✅)
├─ Medium findings avg: 1.8 days (PASS ✅)
└─ Low findings avg: 4.2 days (PASS ✅)
```

## 5. Operational Feedback Engine

### Master Feedback Orchestration

```python
from scripts.operational_feedback_loops import OperationalFeedbackEngine

engine = OperationalFeedbackEngine(db_path)

# Generate comprehensive feedback analysis
summary = engine.generate_feedback_summary(hours=24)

# Results include:
# - total_feedback_items: 47
# - false_positive_rate: 2.1%
# - resolution_rate: 0.92
# - avg_resolution_time: 1.8 hours
# - trending_issues: ["hallucination", "retrieval_ranking", ...]
# - recommendation: "action_items"

# Get action items
actions = engine.get_action_items()
# [
#     {
#         "priority": "high",
#         "type": "investigate_false_positives",
#         "count": 12,
#         "recommendation": "Review regex patterns"
#     },
#     {
#         "priority": "medium",
#         "type": "audit_resolution",
#         "count": 3,
#         "recommendation": "Follow up on pending findings"
#     }
# ]
```

## 6. Real-World Feedback Scenarios

### Scenario 1: Hallucination Trend

```
Timeline:
Day 1: 0 hallucinations
Day 2: 1 hallucination
Day 3: 2 hallucinations → Noticed
Day 4: 3 hallucinations → Pattern confirmed
Day 5: 4 hallucinations → Escalating

Feedback:
├─ Reviewer: "LLM is over-generalizing"
├─ Examples: Numerical claims without support
├─ Pattern: Observed in 80% of cases

Investigation:
├─ LLM prompt analysis
├─ System temperature: Was 0.8, maybe too high?
├─ Context window: Only includes last 3 chunks?

Fix:
├─ Lower temperature to 0.3
├─ Expand context window to 5 chunks
└─ Add explicit "only cite what's in sources"

Result: Hallucinations drop to 0.5% ✅
```

### Scenario 2: False Positive Storm

```
Timeline:
Hour 1-6: Normal FP rate 1.2%
Hour 7: FP rate jumps to 15% ⚠️ ALERT
Hour 8: Still 14% 🚨 CRITICAL

Root Cause:
├─ New batch of files ingested
├─ Files contain example code with "password="
├─ Example: `password = "test_value_123"`
└─ Regex flagging all of them

Quick Fix (90 minutes):
├─ Whitelist "example", "test" contexts
├─ FP rate drops to 2% (not perfect, but better)
└─ Re-scan batch with new rules

Permanent Fix (4 hours):
├─ Review and improve regex context matching
├─ Add field-specific handling
├─ FP rate stabilizes at 0.7% ✅
```

### Scenario 3: Retrieval Drift

```
Timeline:
Daily corrections: 3-5 per day (normal)
Day 8: 12 corrections (spike)
Day 9: 15 corrections (escalating)

Analysis:
├─ Correction reason: "temporal_mismatch"
├─ Issue: Recent documents not ranking high
├─ Cause: Embedding model needs retraining?
├─ OR: New document format causing issues?

Investigation:
├─ Check recent ingestion
├─ Found: 200 new files added (different structure)
├─ Sample: 18/20 corrections related to new files
└─ Root: New file format has poor title extraction

Solution:
├─ Improve title extraction for new format
├─ Re-index newly ingested documents
├─ Monitor corrections rate

Result: Back to 4 corrections/day ✅
```

## 7. Continuous Improvement Workflow

### Daily Operations

```
08:00 AM: Review previous day
  ├─ High-priority feedback summary
  ├─ Any critical issues? (FP rate >3%, hallucination spike)
  ├─ False negative reports?
  └─ Action items?

12:00 PM: Mid-day check
  ├─ System health status
  ├─ Any anomalies appearing?
  └─ Proactive monitoring

04:00 PM: End-of-day analysis
  ├─ Triage feedback by severity
  ├─ Assign to teams if needed
  ├─ Document trends
  └─ Plan next day actions
```

### Weekly Review

```
Monday 09:00 AM: Weekly Feedback Review
  ├─ Aggregate 7 days of data
  ├─ Identify patterns
  ├─ Root cause analysis
  ├─ Propose tuning changes
  ├─ Document decisions
  └─ Plan implementations

Wednesday: Implementation
  ├─ Code changes for identified issues
  ├─ Testing on production data
  ├─ Validation against corrections
  └─ Deploy if improved

Friday: Validation
  ├─ Monitor new metrics
  ├─ Compare to baseline
  ├─ Document improvement
  └─ Next week planning
```

### Monthly Review

```
First Monday: Monthly Retrospective
  ├─ 30-day trend analysis
  ├─ Effectiveness of improvements
  ├─ New patterns identified
  ├─ Capacity/scalability assessment
  ├─ Team feedback
  └─ Quarterly planning

Deliverables:
  ├─ Monthly operational report
  ├─ Metrics dashboard
  ├─ Findings and recommendations
  └─ Resource allocation for next month
```

## 8. Metrics & KPIs

### Key Performance Indicators

```
Metric                  Target      Current    Trend
────────────────────────────────────────────────────
False positive rate     <1%         1.2%       →
False negative rate     <2%         1.8%       ↓
Hallucination rate      <1%         0.8%       ↓
Retrieval accuracy      >85%        84%        →
Feedback resolution     >90%        92%        ↑
Avg resolution time     <2h         1.7h       ↑

Status: Generally healthy, slight concerns on FP rate
Action: Investigate FP patterns this week
```

---

**End of Operational Feedback Loops Documentation**
