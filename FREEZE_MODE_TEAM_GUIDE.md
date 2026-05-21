# Operational Freeze Mode - Team Guide

**Effective**: 2026-05-22  
**Duration**: Until operational stability achieved (target: 2-4 weeks)  
**Mode**: 🔴 PRODUCTION OPERATIONS ONLY  

---

## What This Means For You

### If You're a Developer

**Your Job**: Fix real, verified production problems

**What You CAN Do**:
- ✓ Fix bugs that users report
- ✓ Optimize code that's actually slow
- ✓ Improve UX friction that causes real abandonment
- ✓ Add monitoring/logging for operational insights
- ✓ Small patches to support pain point fixes (< 50 LOC)

**What You CANNOT Do**:
- ❌ Refactor architecture "to be cleaner"
- ❌ Add new features "that would be nice"
- ❌ Optimize code without performance data
- ❌ Experiment with new approaches
- ❌ Expand infrastructure preemptively

**Example Decision**:
```
Developer: "I think we should cache all embeddings in Redis"
Response: "Do we have data showing embeddings are slow?"
  - YES: Proceed, measure improvement
  - NO: Measure first, then decide
```

### If You're in Operations/QA

**Your Job**: Collect data and identify real problems

**What You DO**:
- ✓ Monitor all system metrics
- ✓ Log every failure/hallucination/complaint
- ✓ Categorize operational issues
- ✓ Track pain point frequencies
- ✓ Generate daily/weekly reports
- ✓ Escalate critical issues immediately

**What You DON'T Do**:
- ❌ Guess at root causes without data
- ❌ Assume something needs fixing without incidents
- ❌ Recommend changes without evidence
- ❌ Defer logging/monitoring work

**Example Work**:
```
Daily Task:
1. Review overnight logs (ingestion, retrieval, hallucinations)
2. Count failure types & categories
3. Identify top 3 pain points from user feedback
4. Flag any critical incidents
5. Update operational dashboard
```

### If You're Product/UX

**Your Job**: Listen to users, validate priorities

**What You DO**:
- ✓ Collect user feedback
- ✓ Prioritize pain points by impact
- ✓ Validate that fixes solve real problems
- ✓ Measure UX improvements post-fix
- ✓ Recommend based on data

**What You DON'T Do**:
- ❌ Suggest features outside operational scope
- ❌ Request work without data support
- ❌ Plan next release during freeze
- ❌ Defer user research

**Example Work**:
```
Weekly Priority Meeting:
1. Review pain point frequencies
2. Assess user impact of each
3. Identify which fixes are highest-leverage
4. Confirm with engineering feasibility
5. Schedule top 3 for next sprint
```

### If You're a Reviewer

**Your Job**: Work at sustainable pace, maintain quality

**What You DO**:
- ✓ Report decision fatigue (after 30 reviews)
- ✓ Note when criteria are unclear
- ✓ Flag hallucinations/errors
- ✓ Take breaks when needed
- ✓ Provide feedback on confusing cases

**What You DON'T Do**:
- ❌ Power through fatigue to hit quotas
- ❌ Skip breaks to finish faster
- ❌ Skip flagging problems because you're tired
- ❌ Complain about workload without documenting

**Example Feedback**:
```
Daily Log:
- Reviewed 45 answers (HIGH - usually 35)
- Decision fatigue kicked in after review #28
- Flagged 5 hallucinations in last batch
- Took one 10-minute break (insufficient)
- Error rate: 7% (above 5% target)
→ RECOMMENDATION: Reduce daily workload to 35
```

---

## Your Role in 7 Days

### Day 1 (Today): Activation

**All Developers**:
- [ ] Read this guide
- [ ] Understand freeze mode constraints
- [ ] Disable any in-progress feature work
- [ ] Focus on critical bug fixes only

**All Operations**:
- [ ] Activate all monitoring
- [ ] Start collecting baseline data
- [ ] Set up daily report generation
- [ ] Brief team on what to log

**All Product/UX**:
- [ ] Start user feedback collection
- [ ] Categorize current pain points
- [ ] Prepare for priority meeting (Friday)

**All Reviewers**:
- [ ] Note current workload
- [ ] Start logging fatigue signals
- [ ] Report decision difficulty
- [ ] Take regular breaks

### Days 2-4: Observation & Data Collection

**All Teams**:
- [ ] Continue standard work
- [ ] Log everything (especially failures/complaints)
- [ ] No code changes unless critical bugs
- [ ] Daily check-ins on emerging patterns

**Operations Focus**:
- Retrieve 3-day baseline data on:
  - Ingestion success rates
  - Retrieval failure patterns
  - Citation usage metrics
  - Hallucination incidents
  - Reviewer workload & accuracy

### Day 5 (Friday): First Analysis

**Operations**:
- [ ] Generate comprehensive weekly report
- [ ] Identify top 3 pain points
- [ ] Calculate impact of each
- [ ] Prioritize by user benefit / fix effort

**Product**:
- [ ] Validate priorities with user data
- [ ] Confirm urgency levels
- [ ] Prepare recommendations

**Developers**:
- [ ] Review priorities
- [ ] Estimate effort for each
- [ ] Identify dependencies/blockers
- [ ] Plan sprint accordingly

### Days 6-7: Planning

**All Teams**:
- [ ] Know what you're working on next
- [ ] Understand why (data-driven)
- [ ] Clear on constraints (freeze mode rules)
- [ ] Ready for sprint planning

---

## The 6 Operational Goals

### Goal 1: Real-World Ingestion Workflows 🔄

**What You Track**:
```
Daily Ingestion Report
├─ Total documents: [N]
├─ Success rate: [%]
├─ Avg processing time: [Xms]
├─ Peak memory: [Y MB]
├─ Failure categories:
│  ├─ Parsing errors: [%]
│  ├─ Timeouts: [%]
│  ├─ Encoding issues: [%]
│  └─ Other: [%]
└─ Trend: [IMPROVING|STABLE|DEGRADING]
```

**Who Does This**: Operations / Data Team

**What Developers Do If Failure Detected**:
- Only if > 5% failure rate
- Only if trend is worsening
- Only for VERIFIED root cause

### Goal 2: Operational Feedback Collection 📊

**What You Track**:
```
Weekly Feedback Summary
├─ Total feedback events: [N]
├─ Satisfaction: [4-5 stars: X%, 3 stars: Y%, 1-2 stars: Z%]
├─ Top complaint categories:
│  ├─ [Problem]: [Frequency]
│  ├─ [Problem]: [Frequency]
│  └─ [Problem]: [Frequency]
├─ Citation engagement:
│  ├─ Click rate: [%]
│  ├─ Read rate: [%]
│  └─ Verification rate: [%]
└─ Recommended actions: [...]
```

**Who Does This**: Product / UX Team

**What Developers Do**:
- Fix problems reported by > 5% of users
- Measure impact before & after fix
- Defer anything affecting < 1% of users

### Goal 3: Retrieval Failure Logging 🔍

**What You Track**:
```
Daily Retrieval Health
├─ Query success rate: [%]
├─ Failure types:
│  ├─ Wrong document: [%] (n cases)
│  ├─ Partial matches: [%] (n cases)
│  ├─ Diluted results: [%] (n cases)
│  ├─ No relevant docs: [%] (n cases)
│  └─ Latency timeouts: [%] (n cases)
├─ Top failing query patterns:
│  └─ [Query type]: [% failure rate]
└─ Recommended: Fix [Query type] with [Approach]
```

**Who Does This**: Operations / ML Team

**What Developers Do**:
- Only if failure rate > 8% or trending worse
- Add monitoring/logging
- Optimize ONLY after profiling

### Goal 4: Hallucination Incident Tracking 🚨

**What You Track**:
```
Daily Hallucination Log
├─ Incidents today: [N]
├─ Detection method:
│  ├─ User reported: [%]
│  ├─ Reviewer caught: [%]
│  └─ System detected: [%]
├─ Severity:
│  ├─ Critical (safety risk): [Count]
│  ├─ High (factual error): [Count]
│  ├─ Medium (partial false): [Count]
│  └─ Low (misleading): [Count]
├─ Root causes:
│  ├─ [Cause]: [%]
│  └─ [Cause]: [%]
└─ Recommended fixes: [...]
```

**Who Does This**: Operations / QA Team

**What Developers Do**:
- Critical incidents → immediate fix
- High severity → fix this week
- Medium/Low → add to next sprint
- For ALL: Add monitoring to prevent recurrence

### Goal 5: Citation Usefulness Measurement 📝

**What You Track**:
```
Weekly Citation Analysis
├─ Citations provided: [Total]
├─ User engagement:
│  ├─ Click rate: [%]
│  ├─ Read rate: [%]
│  └─ Verification rate: [%]
├─ Satisfaction:
│  ├─ Very helpful: [%]
│  ├─ Somewhat helpful: [%]
│  └─ Not helpful: [%]
├─ Top problems:
│  ├─ Can't find text: [%]
│  ├─ Out of context: [%]
│  ├─ Too technical: [%]
│  ├─ Doesn't support claim: [%]
│  └─ Outdated: [%]
└─ High-impact fix: [Problem] (affecting [%])
```

**Who Does This**: Product / UX Team

**What Developers Do**:
- Top problem (can't find text) → fix immediately
- High-frequency problems → schedule this week
- Low-frequency problems → defer to next cycle

### Goal 6: Reviewer Fatigue Monitoring 😟

**What You Track**:
```
Daily Reviewer Status
├─ Avg reviews/day: [X] (target: 35)
├─ Error rate:
│  ├─ Morning: [%]
│  ├─ Afternoon: [%]
│  └─ Evening: [%] (expect higher)
├─ Fatigue indicators:
│  ├─ Reviewers overloaded (> 60): [Count]
│  ├─ Reviewers skipping breaks: [Count]
│  └─ Error rate rising: [YES|NO]
├─ Break patterns:
│  ├─ Avg reviews before break: [N]
│  └─ Break compliance: [%]
└─ Recommended actions:
   ├─ Redistribute workload?
   ├─ Enforce breaks?
   └─ Adjust thresholds?
```

**Who Does This**: Operations Lead

**What Developers Do**:
- If fatigue detected: Implement fatigue management features
- If review criteria unclear: Codify decision rubric
- If escalation delays: Optimize escalation workflow

---

## Decision Framework During Freeze

**When someone suggests work**:

```
Question 1: Is this operationally necessary?
  ↓
  NO → DEFER (log for post-freeze)
  YES ↓
  
Question 2: Do we have data showing the problem?
  ↓
  NO → COLLECT DATA FIRST
  YES ↓
  
Question 3: Is this a verified production issue?
  ↓
  NO → DEFER
  YES ↓
  
Question 4: What's the fix effort?
  ↓
  < 50 LOC ✓ PROCEED
  50-200 LOC → Check impact/effort ratio
  > 200 LOC → Get approval from lead
  
Question 5: How many users affected?
  ↓
  < 1% → DEFER
  1-5% → Schedule this week
  > 5% → PRIORITY THIS WEEK
```

---

## What Success Looks Like

### Week 1 (This Week)
- ✓ Data collection infrastructure working
- ✓ Daily operational reports generated
- ✓ Top 3 pain points identified
- ✓ 1-2 critical bugs fixed
- ✓ No new features started
- ✓ Team aligned on freeze constraints

### Week 2-4
- ✓ Stable operational data flowing
- ✓ Metrics meeting success thresholds
- ✓ Top 5 pain points partially addressed
- ✓ Reviewer fatigue reduced
- ✓ Hallucination rate stable/improving
- ✓ User satisfaction improving

### Exit Criteria
- ✓ 2 weeks of stable operations (no critical incidents)
- ✓ Operational data collection proven
- ✓ All daily reports automated
- ✓ Top 5 pain points fixed
- ✓ Metrics meet success criteria
- ✓ Team consensus: "Ready for normal development"

---

## Important Reminders

### During Freeze Mode

**Daily**:
- [ ] Check for critical incidents (first thing)
- [ ] Review operational metrics
- [ ] Update pain point status
- [ ] Log any failures/complaints
- [ ] Report blockers immediately

**Weekly**:
- [ ] Generate operational report
- [ ] Prioritize next fixes
- [ ] Validate metrics & trends
- [ ] Adjust if needed
- [ ] Plan next sprint

**Never**:
- ❌ Assume we should build something
- ❌ Optimize without data
- ❌ Expand scope beyond operational feedback
- ❌ Skip logging/monitoring
- ❌ Prioritize nice-to-have over verified problems

### When You're Unsure

Ask these questions:
1. "Is this a verified problem?" → If NO, measure first
2. "Do users care about this?" → If NO, defer
3. "Is this blocking production?" → If NO, defer
4. "Have we tried the simple fix?" → If NO, try it first
5. "Do we have data to show it worked?" → If NO, add monitoring

---

## Resources

- **Full Policy**: OPERATIONAL_FREEZE_MODE.md
- **Daily Dashboard**: DAILY_OPERATIONAL_DASHBOARD.md
- **Pain Points**: ALPHA_TRUST_FINDINGS.md (Priority 1-7)
- **Quick Ref**: This guide

---

## Questions?

**Ask**: Operations Lead / Product Manager  
**Document**: Everything in operational logs  
**Share**: Daily findings in team standup  
**Escalate**: Immediately if operational blocker  

---

**Freeze Mode**: 🔴 ACTIVE  
**Status**: Day 1 of operational observation  
**Next Update**: Daily at 5pm  
**Questions?**: Reach out to Operations Lead

*Remember: This is not about building. This is about learning what actually matters.*
