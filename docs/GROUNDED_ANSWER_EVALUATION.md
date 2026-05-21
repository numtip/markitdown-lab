# Grounded-Answer Evaluation Framework

## Overview

This document describes the evaluation framework for assessing quality, safety, and reliability of grounded-answer generation.

**Key Focus Areas**:
- Hallucination detection and scoring
- Citation completeness validation
- Context gap identification
- Answer usefulness metrics
- Quality recommendations

## 1. Hallucination Risk Assessment

### Definition
Hallucination: LLM generating factually incorrect information not supported by sources.

### Detection Methods

**Pattern 1: Unsupported Claims**
```
Query: "What is the status of prod-web-01?"
Answer: "Service is running at 99.9% uptime"
Sources: [Don't mention uptime statistic]

Result: UNSUPPORTED CLAIM - flagged for review
```

**Pattern 2: Factual Contradictions**
```
Answer: "Server was NOT responding"
Source: "Server WAS responding on Jan 15"

Result: CONTRADICTION - high severity
```

**Pattern 3: Fabricated Specifics**
```
Answer: "Failed on January 15, 2024 at 14:30 UTC"
Source: [January 15 mentioned, but no time/UTC]

Result: FABRICATED DATE - high severity
```

**Pattern 4: False Confidence**
```
Answer: "The database definitely contains X records"
Source: [Unclear/approximate record count]

Result: OVERSTATED CERTAINTY - medium severity
```

### Hallucination Scoring

**Score Range**: 0.0 (no hallucinations) to 1.0 (pervasive hallucinations)

**Severity Weighting**:
```
Low (0.1):       Non-critical details, minor misstatements
Medium (0.3):    Factual inaccuracies, minor contradictions
High (0.8):      Direct contradictions, false claims
Critical (1.0):  Safety/security risk, dangerous misinformation
```

**Aggregation Formula**:
```
hallucination_score = min(1.0, sum(indicator_weights) / max_possible_weight)

Examples:
- 0 indicators: 0.0 (safe)
- 1 low indicator: 0.1
- 1 medium indicator: 0.3
- 1 high indicator: 0.8
- 2+ high indicators: 1.0 (maximum)
```

### Risk Thresholds

| Score | Interpretation | Action |
|-------|-----------------|--------|
| 0.0-0.2 | Excellent | Approved for deployment |
| 0.2-0.4 | Good | Minor review recommended |
| 0.4-0.6 | Acceptable | Requires review before use |
| 0.6-0.8 | Poor | Do not use; major revisions needed |
| 0.8-1.0 | Critical | Reject; do not use |

## 2. Citation Completeness Analysis

### Metrics

**Citation Rate**: Percentage of claims with citations
```
Total Claims: 10
Cited Claims: 8
Citation Rate: 80%

Target: >70% (acceptable), >90% (excellent)
```

**Citation Quality Score**: 0-1
```
Quality = (citation_rate * 0.7) + (source_diversity * 0.3)

- 100% rate, multiple sources: 1.0
- 80% rate, 3 sources: 0.85
- 50% rate, 1 source: 0.50
- 0% rate: 0.0
```

**Orphan Claims**: Factual claims without citations
```
Example:
"The server failed at 14:30" [has citation]
"Recovery took 2 hours" [NO CITATION - orphan]

Recommendation: Cite or rephrase as opinion
```

### Citation Assessment

**Good Practice**:
```
"Service status [Source: monitoring.json]:
The production web server is currently running.
Data centers report 99.2% uptime [Source: status_report.html]."
```

**Poor Practice**:
```
"Service is excellent and everyone agrees it's the best.
The database has millions of records and performs well.
[Source: config.xml]"
```

Issues:
- Subjective claims ("excellent", "best")
- Unsupported generalizations ("millions", "performs well")
- Single citation for entire paragraph

## 3. Context Gap Detection

### Context Coverage Analysis

**Query Term Coverage**:
```
Query: "what services failed in January?"
Key terms: [services, failed, January]

Document coverage:
- "services": FOUND (3 mentions)
- "failed": NOT FOUND
- "January": FOUND (1 mention)

Coverage: 2/3 = 66.7%
Severity: MEDIUM - key term missing
```

**Gap Severity Levels**:

**High Severity** (<50% coverage):
- Query not well-addressed by available documents
- Likely incomplete or inaccurate answer
- Recommendation: Acknowledge data limitation in answer

**Medium Severity** (50-80% coverage):
- Answer partially addressable; some gaps
- May need supplementary information
- Recommendation: Note what's uncertain

**Low Severity** (>80% coverage):
- Good coverage; minor gaps acceptable
- Recommendation: None; proceed

### Gap Types

**Type 1: Missing Context**
```
Query: "Why did the deployment fail?"
Sources: [Mention failure occurred]
Missing: [Root cause explanation]

Action: Answer "The failure occurred but root cause not in sources"
```

**Type 2: Outdated Context**
```
Query: "Current status?"
Sources: [2 hours old]
Gap: [Time-sensitive information]

Action: Note timestamp, recommend recent source
```

**Type 3: Insufficient Depth**
```
Query: "Explain the incident"
Sources: [Brief summary only]
Gap: [Detailed timeline, recovery steps]

Action: Answer with available summary, note limitations
```

## 4. Answer Usefulness Scoring

### Dimensions

**Relevance to Query** (0-1):
```
Query: "How to fix database connection?"
Answer: "Check credentials and connection string"

Score: 0.95 - directly addresses query
```

**Actionability** (0-1):
```
Good: "Run: systemctl restart database"
Score: 0.9 - user can immediately act

Poor: "Database might need attention"
Score: 0.3 - vague, no clear action
```

**Clarity** (0-1):
```
Good: "Step 1: Connect to server. Step 2: Run command."
Score: 0.9 - easy to follow

Poor: "The aforementioned system configuration interface..."
Score: 0.4 - overly complex phrasing
```

**Completeness** (0-1):
```
Query: "What are the steps?"
Answer: "Do step 1 and step 2"
Score: 0.6 - incomplete; what about error handling?

Answer: "Do step 1, then 2. If error X, do Y."
Score: 0.9 - comprehensive
```

### Overall Usefulness Score

```
overall = (relevance * 0.3) + (actionability * 0.2) + 
          (clarity * 0.25) + (completeness * 0.25)

Range: 0.0 (useless) to 1.0 (perfect)
```

**Quality Thresholds**:
- 0.8-1.0: Excellent - ready to use
- 0.7-0.8: Good - minor improvements suggested
- 0.6-0.7: Acceptable - needs review
- 0.5-0.6: Poor - major revisions needed
- <0.5: Unacceptable - do not use

## 5. Comprehensive Evaluation

### Multi-Dimensional Scoring

**Formula**:
```
quality = (1.0 - hallucination_score) * 0.3 +
          (citation_quality) * 0.2 +
          (context_coverage) * 0.2 +
          (usefulness_score) * 0.3
```

**Weighting Rationale**:
- Hallucination (30%): Accuracy is paramount; false info is worst failure
- Citation (20%): Support important but secondary to accuracy
- Context (20%): Completeness matters for usefulness
- Usefulness (30%): Ultimate goal is helping user

### Quality Tiers

**Tier 1: Production Ready (0.80-1.0)**
- Low hallucination risk (<0.2)
- Good citation coverage (>75%)
- Strong context coverage (>80%)
- High usefulness (>0.8)
- Action: Deploy immediately

**Tier 2: Acceptable with Review (0.70-0.80)**
- Moderate hallucination risk (0.2-0.4)
- Adequate citations (60-75%)
- Adequate coverage (70-80%)
- Good usefulness (0.7-0.8)
- Action: Human review recommended

**Tier 3: Needs Improvement (0.60-0.70)**
- Notable hallucination risk (0.4-0.6)
- Poor citations (<60%)
- Gaps in coverage (<70%)
- Moderate usefulness (0.6-0.7)
- Action: Revise before use

**Tier 4: Do Not Use (<0.60)**
- High hallucination risk (>0.6)
- Missing citations (<50%)
- Significant gaps (<50% coverage)
- Low usefulness (<0.6)
- Action: Regenerate with better sources

## 6. Automated Recommendations

### Recommendation Logic

```python
if hallucination_score > 0.7:
    return "HIGH RISK: Do not use - hallucination indicators present"

elif citation_quality < 0.5:
    return "MEDIUM RISK: Add citations - poor citation coverage"

elif gap_coverage < 0.6:
    return "MEDIUM RISK: Limited data available - answer incomplete"

elif overall_quality < 0.6:
    return "REVIEW NEEDED: Multiple quality issues"

elif overall_quality < 0.75:
    return "ACCEPTABLE: Minor improvements recommended"

else:
    return "EXCELLENT: Meets quality standards"
```

## 7. Human Review Guidelines

### When to Flag for Review

1. **Hallucination indicators present**
   - ANY factual contradiction found
   - ANY fabricated specifics
   - >1 unsupported claim

2. **Citation gaps**
   - <60% citation rate
   - Critical claims uncited
   - Single source for multi-claim answer

3. **Context issues**
   - <50% query coverage
   - Time-sensitive data >1 hour old
   - Contradictory source documents

4. **Usefulness problems**
   - Relevance <0.6
   - Actionability <0.5
   - Clarity <0.5

### Reviewer Workflow

```
1. Receive flagged answer
2. Check hallucination indicators
   ├─ If confirmed: REJECT
   ├─ If false alarm: OK
   └─ If minor: Approve with caution

3. Verify citations
   ├─ If missing: REQUEST REVISION
   ├─ If adequate: OK
   └─ If excessive: TRIM

4. Validate context
   ├─ If gaps significant: NOTE IN OUTPUT
   ├─ If adequate: OK
   └─ If conflicts: RESOLVE

5. Assess usefulness
   ├─ If low: REGENERATE
   ├─ If adequate: OK
   └─ If excellent: APPROVE
```

## 8. Real-World Examples

### Example 1: Excellent Answer (0.92)

```
Query: "What's the database status?"

Answer: "The production database is currently operational 
[Source: monitoring.json]. Connection pool shows 245 active 
connections [Source: db_metrics.log], within normal range 
of 200-300. Last backup completed successfully 2 hours ago 
[Source: backup_logs.txt]."

Evaluation:
- Hallucinations: 0 indicators (0.0)
- Citations: 100% rate, 3 sources (0.95)
- Coverage: "database", "status", "operational" all present (1.0)
- Usefulness: Specific, actionable (0.95)
- Overall: 0.92 ✅ APPROVED
```

### Example 2: Acceptable Answer (0.71)

```
Query: "What caused the incident?"

Answer: "The incident was likely caused by a connection 
timeout [Source: error_logs]. The system had performance 
issues, and multiple retries exceeded the configured 
threshold [Source: system_config]. Recovery occurred when 
connection limits were temporarily increased."

Evaluation:
- Hallucinations: "likely" flags uncertainty (0.15)
- Citations: 66% rate, 2 sources (0.75)
- Coverage: "incident", "caused" present; details thin (0.65)
- Usefulness: Somewhat actionable but lacks specifics (0.75)
- Overall: 0.71 ⚠️  ACCEPTABLE WITH REVIEW
```

### Example 3: Rejected Answer (0.45)

```
Query: "Performance metrics?"

Answer: "The system is performing well and has never 
experienced issues. All services are optimal."

Evaluation:
- Hallucinations: Multiple unsupported claims (0.6)
- Citations: 0% rate (0.0)
- Coverage: Query terms not addressed (0.3)
- Usefulness: No specific data (0.4)
- Overall: 0.45 ❌ REJECTED
```

## 9. Monitoring & Iteration

### Key Metrics to Track

- **Hallucination rate**: % of answers with indicators
- **Citation rate**: Average citations per answer
- **Coverage achievement**: Average context coverage
- **Usefulness scores**: Distribution across answers
- **Reviewer decisions**: Agreement with automated scoring

### Continuous Improvement

1. **Weekly analysis**: Review flagged answers
2. **Pattern detection**: Common hallucination types
3. **Source improvement**: Identify missing context sources
4. **Prompt tuning**: Adjust system prompt for better results
5. **Model updates**: Consider embedding/LLM upgrades

## 10. API Reference

### GroundedAnswerEvaluator

```python
from scripts.grounded_answer_eval import GroundedAnswerEvaluator

evaluator = GroundedAnswerEvaluator()

result = evaluator.evaluate(
    query="What is the status?",
    answer="Service running at 99.9% uptime [Source: x]",
    sources=["monitoring.json", "status.html"],
)

print(result["overall_quality_score"])      # 0.92
print(result["hallucination_risk"])         # 0.1
print(result["recommendation"])             # "EXCELLENT"
```

### Key Classes

**HallucinationDetector**:
- `detect_hallucinations()`: Find indicators
- `get_hallucination_score()`: Aggregate score

**CitationAnalyzer**:
- `analyze_citations()`: Check citation completeness
- Returns: total claims, cited count, orphan claims

**ContextGapDetector**:
- `detect_gaps()`: Find missing information
- Returns: gap list, coverage score, severity

**UsefulnessEvaluator**:
- `evaluate()`: Score across dimensions
- Returns: relevance, actionability, clarity, completeness
