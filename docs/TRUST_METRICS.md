# Trust Metrics Framework

## Overview

Comprehensive trust scoring framework for pilot operations:
- User confidence in answers
- Citation usefulness and quality
- Evidence readability and clarity
- Answer explainability and reasoning

**Objective**: Measure and improve user trust in system outputs through multi-dimensional scoring.

---

## 1. User Confidence Scoring

### Confidence Levels

```
Level           Percentage      Meaning
────────────────────────────────────────
VERY_LOW        0-20%           User has serious doubts
LOW             20-40%          User is uncertain
MODERATE        40-60%          User is somewhat confident
HIGH            60-80%          User is fairly confident
VERY_HIGH       80-100%         User is very confident
```

### Confidence Drivers

**What increases confidence**:
```
Factor                      Impact
──────────────────────────────────
Clear citations             +20-30%
High-quality evidence       +15-25%
Simple language             +10-15%
Expert sources              +15-20%
Multiple sources            +10-15%
```

**What decreases confidence**:
```
Factor                      Impact
──────────────────────────────────
No citations                -30-40%
Poor evidence quality       -20-30%
Jargon/complexity           -10-20%
Unknown sources             -15-25%
Single source               -10-15%
```

### Recording Confidence

```python
from scripts.trust_metrics import UserConfidenceScoringEngine

engine = UserConfidenceScoringEngine(db_path)

# User rates confidence in answer
confidence = UserConfidenceScore(
    answer_id=1001,
    user_id="user_alice",
    confidence_level="high",
    confidence_pct=75,
    reasoning="Citations were clear and sources are reputable",
    citation_confidence_impact=25,
    evidence_clarity_impact=20,
    previous_success_impact=15,
    source_reputation_impact=15
)

engine.record_confidence(confidence)

# Get average confidence
avg = engine.get_average_confidence(answer_id=1001)
print(f"Average user confidence: {avg:.1f}%")
```

### Confidence Targets

```
User Type           Target          Current     Gap
─────────────────────────────────────────────────
General users       75%+            68%         -7%
Power users         80%+            74%         -6%
Internal team       85%+            82%         -3%

Gap Analysis:
├─ General users: Need better evidence explanation
├─ Power users: Need more source diversity  
└─ Internal team: Close to target
```

---

## 2. Citation Usefulness

### Citation Quality Tiers

```
Usefulness      Quality         Definition
────────────────────────────────────────
ESSENTIAL       0.9-1.0         Can't understand without
HELPFUL         0.75-0.9        Significantly clarify
SOMEWHAT        0.5-0.75        Help a bit
UNHELPFUL       0.25-0.5        Don't really help
NOT_PRESENT     0.0             No citations
```

### Citation Assessment

```python
from scripts.trust_metrics import CitationUsefulnessAnalyzer

analyzer = CitationUsefulnessAnalyzer(db_path)

# User rates citation usefulness
report = analyzer.assess_usefulness(
    answer_id=1001,
    citation_count=3,
    avg_quality=0.87,
    user_rating=5  # 1-5 scale
)
# Classified as: HELPFUL

# Get aggregate data
summary = analyzer.get_usefulness_summary()
```

### Citation Best Practices

**What makes citations useful**:
```
Practice                        Impact
──────────────────────────────────────
Direct quotes                   ++
Specific page references        ++
Source metadata (date, author)  +
Multiple supporting sources     ++
Recent sources                  +
Authoritative sources           ++
```

**What makes citations unhelpful**:
```
Practice                        Impact
──────────────────────────────────────
Generic references              --
Outdated sources                --
Missing context                 --
Contradictory sources           --
Unclear source quality          --
Only one source                 -
```

---

## 3. Evidence Readability

### Readability Levels

```
Level           Complexity      Features
────────────────────────────────────────
VERY_EASY       0.0-0.3         Simple, clear, defined terms
EASY            0.3-0.5         Clear, some technical terms
NEUTRAL         0.5-0.7         Moderate complexity
HARD            0.7-0.85        Complex, domain knowledge needed
VERY_HARD       0.85-1.0        Very complex, specialized
```

### Readability Factors

**Complexity metrics**:
```
Factor                          Weight
──────────────────────────────────────
Average sentence length         20%
Technical term density          25%
Defined terms ratio             30%
Paragraph structure             15%
Clarity of explanation          10%
```

### Assessing Readability

```python
from scripts.trust_metrics import EvidenceReadabilityAnalyzer

analyzer = EvidenceReadabilityAnalyzer(db_path)

# Analyze evidence readability
score = analyzer.assess_readability(
    answer_id=1001,
    total_chunks=4,
    avg_complexity=0.45,
    technical_terms=12,
    defined_terms=9,
    user_understanding=78  # % user understood
)
# Classified as: EASY
# Definition rate: 75% (9 of 12 terms defined)
```

### Improving Readability

**Best practices**:
```
Action                          Expected Impact
──────────────────────────────────────────────
Define technical terms          +15-20%
Use shorter sentences           +10-15%
Add examples                    +15-20%
Use bullet points               +5-10%
Include visuals                 +20-30%
Simplify language               +10-15%
```

---

## 4. Answer Explainability

### Explainability Scoring

```
Score           Definition                      Characteristics
─────────────────────────────────────────────────────────────
EXCELLENT       Well explained (0.85+)          Clear steps, justified conclusion
GOOD            Clear reasoning (0.70-0.85)    Mostly clear, minor gaps
FAIR            Minimal explanation (0.50-0.70) Some explanation, unclear in places
POOR            No explanation (<0.50)         Conclusion without reasoning
```

### Reasoning Clarity Components

**Step-by-step reasoning**:
```python
answer_explainability = AnswerExplainability(
    answer_id=1001,
    reasoning_steps=5,           # How many logical steps
    step_clarity=0.82,           # Average clarity per step (0-1)
    conclusion_justified=True,   # Is conclusion logically justified?
    user_followed_logic=True,    # Could user follow?
    jump_points=[]               # Where logic jumps or gaps
)
# Result: GOOD (0.82 average clarity)
```

### Detecting Explanation Gaps

**Gap types**:
```
Gap Type                    Example                         Impact
────────────────────────────────────────────────────────────
Missing step                "Step 2 then suddenly step 5"  -15%
Unjustified claim          "Therefore X" (no reasoning)    -25%
Incorrect reasoning        "A → B" (actually B ← A)        -30%
Ambiguous transition       "It follows that..."             -10%
Missing context            "Because [something unstated]"   -20%
```

### Measuring Explainability

```python
from scripts.trust_metrics import AnswerExplainabilityAnalyzer

analyzer = AnswerExplainabilityAnalyzer(db_path)

# Assess answer explainability
score = analyzer.assess_explainability(
    answer_id=1001,
    reasoning_steps=4,
    avg_step_clarity=0.88,
    conclusion_justified=True,
    user_followed=True,
    jump_points=["Between step 2 and 3"]
)
# Result: GOOD (despite one minor jump)
```

---

## 5. Comprehensive Trust Profile

### Trust Dimensions

```
Dimension               Weight    Formula                  Current    Target
─────────────────────────────────────────────────────────────────────────
User confidence        30%       confidence_pct           68%        75%
Citation usefulness    25%       citation_quality * 100   74%        80%
Evidence readability   25%       (1 - complexity) * 100   72%        80%
Explainability         20%       step_clarity * 100       78%        85%

Overall trust score: 73.0% / 100%
Recommendation: CAUTION (verify sources)
```

### Trust Score Calculation

```python
from scripts.trust_metrics import TrustMetricsEngine

engine = TrustMetricsEngine(db_path)

profile = engine.assess_answer_trust(
    answer_id=1001,
    user_id="user_alice",
    user_confidence=75,              # 1-100
    citation_quality=0.87,           # 0-1
    evidence_complexity=0.45,        # 0-1 (lower = more readable)
    reasoning_clarity=0.88           # 0-1
)

# Results
print(f"Overall trust: {profile.overall_trust:.1f}%")
print(f"Recommendation: {profile.recommendation}")
# Output:
# Overall trust: 79.0%
# Recommendation: caution
# Issues: None identified
```

### Trust Recommendations

```
Trust Level     Recommendation      Action
──────────────────────────────────────────
80-100%         TRUST               Use as-is
60-80%          CAUTION             Verify sources
40-60%          VERIFY              Need additional review
0-40%           REJECT              Do not use
```

---

## 6. Real-World Trust Scenarios

### Scenario 1: High Trust (85%)

```
Answer: "Database uses 3-tier architecture (web, app, DB layer)"

Trust breakdown:
├─ User confidence: 90%
│  └─ Clear architecture diagram
├─ Citation usefulness: 82%
│  └─ Points to architecture docs (recent)
├─ Evidence readability: 85%
│  └─ Simple explanation, one technical term defined
└─ Explainability: 85%
   └─ Step-by-step, well-reasoned

Overall: 85% (TRUST)
User action: "I'll use this"
```

### Scenario 2: Medium Trust (70%)

```
Answer: "System had availability issues due to database queries"

Trust breakdown:
├─ User confidence: 65%
│  └─ Not sure about root cause
├─ Citation usefulness: 68%
│  └─ Some links, but one broken
├─ Evidence readability: 75%
│  └─ Generally clear
└─ Explainability: 72%
   └─ Mostly explains, one gap between diagnosis and solution

Overall: 70% (CAUTION)
User action: "I'll verify this with team"
```

### Scenario 3: Low Trust (45%)

```
Answer: "Advanced system configuration with 12 parameters"

Trust breakdown:
├─ User confidence: 35%
│  └─ Very technical, unclear to user
├─ Citation usefulness: 40%
│  └─ No citations provided
├─ Evidence readability: 25%
│  └─ Highly complex, many undefined terms
└─ Explainability: 48%
   └─ Jumps between concepts, assumes knowledge

Overall: 45% (VERIFY)
User action: "Need to consult expert"
```

---

## 7. Trust Improvement Roadmap

### Week 1 (Immediate)

```
Action                          Impact          Effort
──────────────────────────────────────────────
Define all technical terms      +5-10%          Low
Add more citations              +10-15%         Low
Include examples                +5-10%          Medium
```

### Week 2-3 (Short-term)

```
Action                          Impact          Effort
──────────────────────────────────────────────
Improve citation quality        +15-20%         Medium
Simplify language               +10-15%         Medium
Add visual explanations         +10-20%         High
```

### Month 2 (Mid-term)

```
Action                          Impact          Effort
──────────────────────────────────────────────
Implement explainability scoring +15-25%        High
Add user feedback loop          +5-10%          Medium
A/B test explanation formats    +10-15%        High
```

---

## 8. Trust Metrics Dashboard

### Daily Dashboard

```
Metric                  Value    Target    Status
─────────────────────────────────────────
Avg user confidence    68%      75%       ⚠️ Below
Citation usefulness    74%      80%       ⚠️ Below
Evidence readability   72%      80%       ⚠️ Below
Explainability        78%      85%       ⚠️ Below
Overall trust         73%      80%       ⚠️ Below

Actions needed:
├─ Improve citation quality (top priority)
├─ Simplify evidence presentation
└─ Add more step-by-step explanations
```

### Weekly Trust Report

```
Dimension              Week 1    Week 2    Trend
────────────────────────────────────────────
User confidence       65%       68%       ↑ +3%
Citation usefulness   70%       74%       ↑ +4%
Evidence readability  68%       72%       ↑ +4%
Explainability       75%       78%       ↑ +3%
Overall trust        69%       73%       ↑ +4%

Progress: On track to meet 75% by end of month
```

---

## 9. Trust Scoring API Reference

### UserConfidenceScoringEngine

```python
# Record confidence
engine.record_confidence(confidence: UserConfidenceScore) → UserConfidenceScore

# Get average
avg_pct = engine.get_average_confidence(answer_id: int) → float

# Classify
level = engine.classify_confidence(confidence_pct: float) → str
```

### CitationUsefulnessAnalyzer

```python
# Assess usefulness
report = analyzer.assess_usefulness(
    answer_id: int,
    citation_count: int,
    avg_quality: float,
    user_rating: Optional[int]
) → CitationUsefulnessReport
```

### EvidenceReadabilityAnalyzer

```python
# Assess readability
score = analyzer.assess_readability(
    answer_id: int,
    total_chunks: int,
    avg_complexity: float,
    technical_terms: int,
    defined_terms: int,
    user_understanding: float
) → EvidenceReadabilityScore
```

### AnswerExplainabilityAnalyzer

```python
# Assess explainability
score = analyzer.assess_explainability(
    answer_id: int,
    reasoning_steps: int,
    avg_step_clarity: float,
    conclusion_justified: bool,
    user_followed: bool,
    jump_points: List[str]
) → AnswerExplainability
```

### TrustMetricsEngine

```python
# Comprehensive assessment
profile = engine.assess_answer_trust(
    answer_id: int,
    user_id: str,
    user_confidence: float,
    citation_quality: float,
    evidence_complexity: float,
    reasoning_clarity: float
) → ComprehensiveTrustProfile
```

---

**End of Trust Metrics Framework**
