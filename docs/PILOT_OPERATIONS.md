# Pilot Operations Framework

## Overview

Operational framework for controlled pilot deployment of MarkItDown Lab RAE system:
- Real user workflows with actual reviewer behavior
- Limited-scope operation (specific users, datasets, documents)
- Comprehensive operational logging
- Continuous feedback collection
- Phase-gated progression (Alpha → Beta → Gamma → Production)

**Goal**: Validate system with real users before full production deployment.

---

## 1. Pilot User Management

### User Cohorts

**Four user cohorts defined**:

```
INTERNAL (15-20 users)
├─ Purpose: Internal team validation
├─ Expertise: Expert to Intermediate
├─ Data access: Full (all documents)
└─ Feedback: Weekly sync + daily channels

POWER_USERS (50-100 users)
├─ Purpose: Expert external validation
├─ Expertise: Expert
├─ Data access: Standard (curated dataset)
└─ Feedback: Structured surveys + issues

GENERAL_USERS (200-500 users)
├─ Purpose: Representative user population
├─ Expertise: Mixed
├─ Data access: Limited (high-quality subset)
└─ Feedback: Usage analytics + optional surveys

CONTROL (200-300 users)
├─ Purpose: Baseline comparison
├─ Status: No pilot access
├─ Comparison: Used to measure pilot impact
└─ Feedback: None (passive monitoring)
```

### User Registration

```python
from scripts.rae_pilot_deployment import PilotUserManager

manager = PilotUserManager(db_path)

# Register internal user
profile = manager.register_pilot_user(
    PilotUserProfile(
        user_id="alice_001",
        cohort_type="internal",
        expertise_level="expert",
        expected_queries_per_day=50,
        primary_use_case="system_validation",
        start_date="2026-05-22",
        data_access_level="full",
        feedback_frequency="weekly"
    )
)

# Get cohort overview
cohort_summary = manager.get_cohort_summary()
# {"internal": 18, "power_users": 75, "general_users": 350, "control": 250}
```

### User Feedback Requirements

```
Cohort          Feedback Frequency      Format
─────────────────────────────────────────────
Internal        Daily + Weekly sync     Chat/email
Power users     Weekly                  Survey + issues
General users   Ad-hoc + analytics      Usage data
Control         None                    Passive only
```

---

## 2. Dataset Curation

### Curation Strategies

**Four strategies available**:

```
RANDOM_SAMPLE
├─ Strategy: Random 10-20% of corpus
├─ Risk: May include problematic content
├─ Use case: Baseline comparison

REPRESENTATIVE
├─ Strategy: Distribution-matched sample
├─ Composition: Mix of document types/quality/age
├─ Use case: General user pilot

CURATED
├─ Strategy: Hand-selected high-quality documents
├─ Composition: Thai/English/mixed, quality >0.85
├─ Use case: Power users, beta phase

GROWTH
├─ Strategy: Expanding dataset over time
├─ Week 1: 500 documents
├─ Week 4: 2000 documents
├─ Use case: Load testing, capacity validation
```

### Creating Curated Datasets

```python
from scripts.rae_pilot_deployment import DatasetCurator

curator = DatasetCurator(db_path)

# Create curated dataset for power users
dataset = curator.create_dataset(
    CuratedDataset(
        dataset_id="curated_powerusers_001",
        name="Power Users Dataset - Phase 1",
        curation_strategy="curated",
        total_documents=500,
        total_chunks=5000,
        document_types=["thai_text", "technical_docs", "mixed_thai_english"],
        source_categories=["government", "technical", "archived"],
        quality_threshold=0.85,
        coverage_pct=15.0
    )
)

# Later retrieve for validation
retrieved = curator.get_dataset("curated_powerusers_001")
print(f"Dataset contains {retrieved.total_documents} documents")
```

### Dataset Quality Tiers

```
Quality Tier    Recognition    Encoding       Coverage    Recommendation
────────────────────────────────────────────────────────────────────
Excellent       >95%           UTF-8 valid    >90%        All cohorts
Good            90-95%         UTF-8 valid    80-90%      All except general
Acceptable      85-90%         Mixed/valid    70-80%      Internal + power
Poor            <85%           Issues         <70%        Internal only
```

---

## 3. Operational Logging

### Log Types

```
Log Type        Example Event           Use Case
────────────────────────────────────────────
QUERY           User searches           Performance/usage
REVIEW          Reviewer approves       Quality monitoring
ESCALATION      Conflict detected       Issue tracking
ERROR           System error            Reliability
```

### Logging API

```python
from scripts.rae_pilot_deployment import PilotOperationLogger

logger = PilotOperationLogger(db_path)

# Log successful query
logger.log_operation(
    PilotOperationLog(
        log_id="log_query_001",
        timestamp=datetime.now().isoformat(),
        user_id="alice_001",
        action_type="query",
        details={
            "query_text": "database maintenance",
            "results_count": 5,
            "top_chunk_id": 123
        },
        success=True,
        latency_ms=145.3
    )
)

# Log error
logger.log_operation(
    PilotOperationLog(
        log_id="log_error_001",
        timestamp=datetime.now().isoformat(),
        user_id="bob_001",
        action_type="query",
        details={"query_text": "broken query"},
        success=False,
        error_message="Query parsing failed"
    )
)

# Retrieve logs
logs = logger.get_operation_logs(
    user_id="alice_001",
    action_type="query",
    hours=24
)
```

### Key Metrics from Logs

```python
# Analyze performance
successful_queries = [log for log in logs if log.success and log.latency_ms]
avg_latency = sum(log.latency_ms for log in successful_queries) / len(successful_queries)
error_rate = sum(1 for log in logs if not log.success) / len(logs)

print(f"Avg latency: {avg_latency:.1f} ms")
print(f"Error rate: {error_rate * 100:.1f}%")
```

---

## 4. Feedback Collection

### Feedback Types

```
Type            Severity    Example                         Action
─────────────────────────────────────────────────────────────────
ISSUE           high        "Query returned wrong results" Investigate
SUGGESTION      low         "Add filter by date"           Backlog
PAIN_POINT      medium      "Manual review too slow"       Process change
SUCCESS         none        "Great integration!"           Document
```

### Feedback Workflow

```
1. User encounters issue/idea
2. User submits feedback (type, content, severity)
3. Feedback recorded with metadata
4. Team triages feedback
5. Action taken (bug fix, feature, process change)
6. Resolution status updated
```

### Collecting Feedback

```python
from scripts.rae_pilot_deployment import PilotFeedbackCollector

collector = PilotFeedbackCollector(db_path)

# Record issue report
feedback = collector.record_feedback(
    PilotUserFeedback(
        feedback_id=f"fb_{uuid.uuid4()}",
        user_id="alice_001",
        timestamp=datetime.now().isoformat(),
        feedback_type="issue",
        content="Query returned 5 results but only 2 were relevant",
        severity="high",
        attachments=["chunk_123", "chunk_456"]
    )
)

# Get feedback summary
summary = collector.get_feedback_summary(hours=24)
# {
#     "total_feedback": 45,
#     "by_type": {"issue": 12, "suggestion": 20, "pain_point": 10, "success": 3},
#     "issues_by_severity": {"high": 4, "medium": 6, "low": 2},
#     "unresolved_issues": 8
# }
```

### Feedback SLA

```
Severity    Response Time    Resolution Time    Owner
──────────────────────────────────────────────────
HIGH        4 hours          1 week              Engineering
MEDIUM      24 hours         2 weeks             Product
LOW         1 week           Month               Backlog
```

---

## 5. Pilot Phases

### Phase Progression

**ALPHA Phase** (Week 1-2)
```
Users: 15-20 internal
Duration: 2 weeks
Goals: 
  ├─ System stability validation
  ├─ Core workflow testing
  ├─ High-severity issue identification
  └─ Performance baseline establishment

Exit criteria:
  ├─ Zero critical issues
  ├─ <1% error rate
  ├─ Avg latency <200ms
  └─ All key workflows functional
```

**BETA Phase** (Week 3-4)
```
Users: 50-100 power users + 15-20 internal
Duration: 2 weeks
Goals:
  ├─ Extended stability testing
  ├─ Feature validation with expert users
  ├─ Edge case discovery
  └─ Performance under load

Exit criteria:
  ├─ No blocker issues
  ├─ Conflict resolution rate >90%
  ├─ User satisfaction >4.0/5
  └─ <0.5% error rate
```

**GAMMA Phase** (Week 5-6)
```
Users: 200-500 general + power users + internal
Duration: 2 weeks
Goals:
  ├─ Scale validation (500+ concurrent)
  ├─ Representative population testing
  ├─ Operational procedure validation
  ├─ Knowledge base building

Exit criteria:
  ├─ <0.3% error rate
  ├─ Avg latency <150ms at scale
  ├─ User adoption >70%
  └─ Support tickets <5/day
```

**PRODUCTION Phase**
```
Users: All users
Duration: Ongoing
Goals:
  ├─ Full production operation
  ├─ Continuous monitoring
  ├─ Performance optimization
  └─ Feature expansion

Targets:
  ├─ <0.1% error rate
  ├─ Avg latency <120ms
  ├─ 99.9% availability
  └─ User satisfaction >4.5/5
```

### Phase Metrics

```python
from scripts.rae_pilot_deployment import PilotPhaseTracker

tracker = PilotPhaseTracker(db_path)

# Record alpha phase results
metrics = tracker.record_phase_metrics(
    PilotPhaseMetrics(
        phase="alpha",
        start_date="2026-05-22",
        end_date="2026-06-04",
        active_users=18,
        total_queries=2500,
        avg_latency_ms=165,
        error_rate=0.008,
        user_satisfaction=4.1,
        issues_found=8,
        critical_blockers=0
    )
)
```

---

## 6. Operational Procedures

### Daily Operations

```
08:00 - System startup
  ├─ Health check (DB, embeddings, API)
  ├─ Review previous night's issues
  └─ Verify all user cohorts online

12:00 - Mid-day checkpoint
  ├─ Check operation logs for errors
  ├─ Monitor latency (target <200ms)
  ├─ Review any escalations
  └─ Check error rate (target <1%)

16:00 - Pre-closeout
  ├─ Collect feedback summary
  ├─ Triage issues for next day
  ├─ Verify all systems stable
  └─ Document operational notes

20:00 - System ready for night
  ├─ Final health check
  ├─ Enable monitoring alerts
  └─ Notify on-call if issues
```

### Weekly Operations

```
MONDAY 09:00 - Phase Review
  ├─ Phase progress vs targets
  ├─ Phase exit criteria check
  ├─ User cohort health assessment
  └─ Adaptation planning

WEDNESDAY 14:00 - Feedback Triage
  ├─ Review all feedback collected
  ├─ Categorize by type/severity
  ├─ Assign to owners
  └─ Create action items

FRIDAY 16:00 - Weekly Metrics
  ├─ Compile pilot week summary
  ├─ Present to steering committee
  ├─ Approve next week adaptations
  └─ User communication
```

### Escalation Procedures

```
Condition                           Action                    Timeline
──────────────────────────────────────────────────────────────────
Error rate >2%                      Stop ingestion            Immediate
Avg latency >500ms                  Alert eng                Immediate
Conflict rate >20%                  Review reviewers          1 hour
User satisfaction <3.5/5            Investigate              4 hours
High-severity issue identified      Page on-call             Immediate
Database performance degradation    Investigate/reindex      4 hours
```

---

## 7. Success Criteria

### Alpha Phase Success

```
Metric                  Target      Status
───────────────────────────────────
Error rate             <1%         ✓ 0.8%
Avg latency            <200ms      ✓ 165ms
Memory leaks           None        ✓ No leaks
Reviewer conflicts     <5%         ✓ 2%
User satisfaction      >3.5/5      ✓ 4.1/5
Critical blockers      0           ✓ 0
```

### Beta Phase Success

```
Metric                  Target      Status
───────────────────────────────────
Error rate             <0.5%       Target
Avg latency            <180ms      Target
Concurrent capacity    50 users    Target
Escalation rate        <10%        Target
User satisfaction      >4.0/5      Target
No. of blockers        0           Target
```

### Gamma Phase Success

```
Metric                  Target      Status
───────────────────────────────────
Error rate             <0.3%       Target
Avg latency            <150ms      Target
Concurrent capacity    500+ users  Target
User adoption          >70%        Target
User satisfaction      >4.5/5      Target
Support burden         <5 tickets  Target
```

---

## 8. Communication Strategy

### Internal Team

```
Frequency    Channel          Content
──────────────────────────────────
Daily        Slack #status    Quick operational update
Weekly       Email            Detailed metrics + decisions
Bi-weekly    Meeting          Deep dives, decisions
Monthly      Report           Executive summary
```

### Pilot Users

```
Cohort          Frequency       Channel         Content
─────────────────────────────────────────────────────
Internal        Daily           Slack           Status
Power users     Weekly          Email           Week summary
General users   Weekly          In-app          Usage tips
Control         Monthly         Email           General updates
```

---

## 9. Risk Management

### Identified Risks

```
Risk                    Probability    Impact    Mitigation
────────────────────────────────────────────────────────────
Data quality issues     Medium         High      Curation + validation
Reviewer fatigue        Medium         Medium    Rotate reviewers + limits
Performance issues      Low            High      Load testing + tuning
User dissatisfaction    Low            Medium    Early feedback loops
Compliance violations   Low            Critical  Audit trails + governance
```

---

**End of Pilot Operations Framework**
