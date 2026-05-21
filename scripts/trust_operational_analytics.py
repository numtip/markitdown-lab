#!/usr/bin/env python3
"""
Trust Operational Analytics

Real-world pilot operations tracking:
- Reviewer fatigue dashboards
- Trust trend analysis
- Escalation bottleneck identification
- Operational friction mapping
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional


class ReviewerHealthStatus(Enum):
    """Reviewer health indicators."""
    FRESH = "fresh"  # Well-rested, productive
    NORMAL = "normal"  # Standard productivity
    FATIGUED = "fatigued"  # Showing fatigue
    EXHAUSTED = "exhausted"  # Critically tired


class TrustTrend(Enum):
    """Trust direction."""
    INCREASING = "increasing"  # Getting better
    STABLE = "stable"  # Steady state
    DEGRADING = "degrading"  # Getting worse
    VOLATILE = "volatile"  # Unpredictable


class EscalationReason(Enum):
    """Why escalation occurred."""
    QUALITY_CONCERN = "quality_concern"  # Answer quality issues
    CITATION_CONFLICT = "citation_conflict"  # Citation problems
    REVIEWER_DISAGREEMENT = "reviewer_disagreement"  # Reviewers disagree
    USER_APPEAL = "user_appeal"  # User challenged decision
    POLICY_VIOLATION = "policy_violation"  # Violates guidelines


class OperationalFrictionCategory(Enum):
    """Categories of operational friction."""
    HUMAN_EFFORT = "human_effort"  # Extra work required
    SYSTEM_LATENCY = "system_latency"  # System slow
    DECISION_COMPLEXITY = "decision_complexity"  # Hard to decide
    COORDINATION_NEEDED = "coordination_needed"  # Requires coordination
    KNOWLEDGE_GAP = "knowledge_gap"  # Missing information


@dataclass
class ReviewerFatigueMetric:
    """Track reviewer fatigue."""
    metric_id: str
    reviewer_id: str
    measurement_date: str  # ISO datetime
    
    # Workload metrics
    reviews_per_day: int
    average_review_time_minutes: float
    decision_reversal_rate: float  # % of decisions changed later
    
    # Fatigue indicators
    error_rate: float  # % of incorrect initial decisions
    citation_verification_skip_rate: float  # % not verifying citations
    response_time_degradation: float  # how much slower than baseline?
    
    # Health assessment
    fatigue_level: str  # ReviewerHealthStatus enum
    fatigue_score: float  # 0-100, 100 = exhausted
    productivity_score: float  # 0-100, normalized
    
    # Causative factors
    workload_intensity: float  # 0-1, task difficulty
    task_context_switches: int  # number of different types of tasks
    break_frequency: float  # breaks per hour
    
    # Recommendations
    needs_break: bool = False
    recommended_break_duration_minutes: int = 0
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class TrustMetric:
    """User trust metrics over time."""
    trust_id: str
    measurement_date: str  # ISO datetime
    
    # Trust levels
    confidence_in_answers: float  # 0-1
    trust_in_citations: float  # 0-1
    trust_in_explainability: float  # 0-1
    overall_trust_score: float  # 0-1 average
    
    # Trust trend
    trust_direction: str  # TrustTrend enum
    trust_change_pct: float  # % change from previous period
    
    # Contributing factors
    positive_factors: list[str] = field(default_factory=list)  # What builds trust
    negative_factors: list[str] = field(default_factory=list)  # What hurts trust
    
    # User feedback
    user_satisfaction_score: float = 0.5  # 0-1
    recommendation_likelihood: float = 0.5  # 0-1, would user recommend?
    
    # Segments
    trust_by_user_segment: dict = field(default_factory=dict)  # {segment: score}
    trust_by_question_type: dict = field(default_factory=dict)  # {type: score}
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EscalationEvent:
    """Documented escalation event."""
    escalation_id: str
    case_id: str
    escalation_reason: str  # EscalationReason enum
    
    # Timeline
    initial_decision_time: str  # ISO datetime
    escalation_triggered_time: str
    escalation_wait_time_minutes: float
    
    # Resolution
    resolution_time: Optional[str] = None  # ISO datetime
    time_to_resolution_minutes: float = 0.0
    
    # Parties involved
    initial_reviewer_id: str = ""
    escalation_reviewer_id: str = ""
    user_involved: bool = False
    
    # Outcome
    initial_decision_overturned: bool = False
    final_decision: str = ""
    
    # Metrics
    complexity_score: float = 0.5  # 0-1, how complex was this case?
    reviewer_confidence_initial: float = 0.5  # 0-1
    reviewer_confidence_final: float = 0.5
    
    # Impact
    user_satisfaction_with_resolution: float = 0.5  # 0-1
    system_credibility_impact: float = 0.0  # negative or positive
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class OperationalFrictionPoint:
    """Identified operational friction."""
    friction_id: str
    category: str  # OperationalFrictionCategory enum
    description: str
    
    # Frequency
    occurrences_per_day: float
    affected_cases_pct: float  # % of cases affected
    
    # Impact metrics
    average_time_overhead_minutes: float
    cumulative_time_waste_per_day: float  # total wasted time
    reviewer_frustration_factor: float  # 0-1
    
    # Severity
    severity: str  # "low", "medium", "high", "critical"
    cascading_impact: bool  # Does this cause other problems?
    
    # Root causes
    root_causes: list[str] = field(default_factory=list)
    
    # Solutions
    potential_solutions: list[str] = field(default_factory=list)
    solution_effort_hours: float = 0.0
    solution_impact_reduction_pct: float = 0.0  # Expected reduction
    
    # Monitoring
    monitoring_metric: str = ""  # What to track
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class OperationalFrictionMap:
    """Map of all operational friction."""
    map_id: str
    measurement_period: str  # "weekly", "daily"
    
    # Friction inventory
    friction_points: list[dict] = field(
        default_factory=list
    )  # [{category, severity, occurrences}]
    
    # Analysis
    total_friction_score: float = 0.0  # 0-100, higher = more friction
    highest_impact_category: str = ""
    
    # Bottlenecks
    bottleneck_operations: list[str] = field(default_factory=list)
    bottleneck_severity: dict = field(default_factory=dict)  # {operation: severity}
    
    # Systemic issues
    systemic_issues: list[str] = field(default_factory=list)
    
    # Recommendations
    recommendations_by_priority: list[dict] = field(default_factory=list)
    estimated_total_improvement_pct: float = 0.0
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class TrustOperationalAnalyzer:
    """Analyze trust and operational metrics."""
    
    def __init__(self):
        self.reviewer_fatigue_metrics: list[ReviewerFatigueMetric] = []
        self.trust_metrics: list[TrustMetric] = []
        self.escalation_events: list[EscalationEvent] = []
        self.friction_points: list[OperationalFrictionPoint] = []
        self.friction_maps: list[OperationalFrictionMap] = []
    
    def measure_reviewer_fatigue(
        self,
        reviewer_id: str,
        reviews_per_day: int,
        avg_review_time_minutes: float,
        error_rate: float,
        decision_reversal_rate: float,
        workload_intensity: float = 0.5,
        task_switches: int = 3,
        break_frequency: float = 2.0,
    ) -> ReviewerFatigueMetric:
        """Measure reviewer fatigue."""
        
        metric_id = f"fatigue_{len(self.reviewer_fatigue_metrics) + 1:04d}"
        
        # Calculate fatigue indicators
        baseline_review_time = 15  # minutes
        response_degradation = (
            max(avg_review_time_minutes - baseline_review_time, 0) / baseline_review_time
        )
        
        # Calculate fatigue score
        fatigue_score = (
            (error_rate * 100) * 0.3
            + (decision_reversal_rate * 100) * 0.2
            + (response_degradation * 100) * 0.2
            + (1.0 - break_frequency / 4.0) * 100 * 0.15  # Assume 4 breaks ideal
            + (task_switches / 5.0 * 100) * 0.15  # Assume 5 switches is max
        )
        
        # Determine fatigue level
        if fatigue_score > 75:
            fatigue_level = "exhausted"
        elif fatigue_score > 50:
            fatigue_level = "fatigued"
        elif fatigue_score > 25:
            fatigue_level = "normal"
        else:
            fatigue_level = "fresh"
        
        # Determine if break needed
        needs_break = fatigue_score > 40
        break_duration = (
            30 if fatigue_score > 60 else 15 if needs_break else 0
        )
        
        # Calculate productivity
        productivity_score = max(100 - fatigue_score, 0)
        
        metric = ReviewerFatigueMetric(
            metric_id=metric_id,
            reviewer_id=reviewer_id,
            measurement_date=datetime.now().isoformat(),
            reviews_per_day=reviews_per_day,
            average_review_time_minutes=avg_review_time_minutes,
            decision_reversal_rate=decision_reversal_rate,
            error_rate=error_rate,
            citation_verification_skip_rate=min(error_rate * 0.5, 0.3),
            response_time_degradation=response_degradation * 100,
            fatigue_level=fatigue_level,
            fatigue_score=min(fatigue_score, 100),
            productivity_score=productivity_score,
            workload_intensity=workload_intensity,
            task_context_switches=task_switches,
            break_frequency=break_frequency,
            needs_break=needs_break,
            recommended_break_duration_minutes=break_duration,
        )
        
        self.reviewer_fatigue_metrics.append(metric)
        return metric
    
    def track_trust_trend(
        self,
        confidence_in_answers: float,
        trust_in_citations: float,
        trust_in_explainability: float,
        user_satisfaction: float = 0.5,
        previous_trust_score: float = 0.6,
    ) -> TrustMetric:
        """Track trust metrics over time."""
        
        trust_id = f"trust_{len(self.trust_metrics) + 1:04d}"
        
        # Calculate overall trust
        overall_trust = (
            confidence_in_answers * 0.4
            + trust_in_citations * 0.35
            + trust_in_explainability * 0.25
        )
        
        # Determine trend
        trust_change_pct = (overall_trust - previous_trust_score) / max(
            previous_trust_score, 0.1
        ) * 100
        
        if trust_change_pct > 5:
            trust_direction = "increasing"
        elif trust_change_pct < -5:
            trust_direction = "degrading"
        elif abs(trust_change_pct) < 2:
            trust_direction = "stable"
        else:
            trust_direction = "volatile"
        
        # Identify factors
        positive_factors = []
        negative_factors = []
        
        if confidence_in_answers > 0.75:
            positive_factors.append("High answer quality")
        if trust_in_citations > 0.8:
            positive_factors.append("Strong citation support")
        if trust_in_explainability > 0.7:
            positive_factors.append("Clear explanations")
        
        if confidence_in_answers < 0.5:
            negative_factors.append("Answer quality concerns")
        if trust_in_citations < 0.5:
            negative_factors.append("Citation issues")
        if trust_in_explainability < 0.5:
            negative_factors.append("Unclear reasoning")
        
        # Recommendation likelihood
        recommendation_likelihood = (
            overall_trust if user_satisfaction > 0.7 else overall_trust * 0.6
        )
        
        metric = TrustMetric(
            trust_id=trust_id,
            measurement_date=datetime.now().isoformat(),
            confidence_in_answers=confidence_in_answers,
            trust_in_citations=trust_in_citations,
            trust_in_explainability=trust_in_explainability,
            overall_trust_score=overall_trust,
            trust_direction=trust_direction,
            trust_change_pct=trust_change_pct,
            positive_factors=positive_factors,
            negative_factors=negative_factors,
            user_satisfaction_score=user_satisfaction,
            recommendation_likelihood=recommendation_likelihood,
        )
        
        self.trust_metrics.append(metric)
        return metric
    
    def record_escalation_event(
        self,
        case_id: str,
        escalation_reason: str,
        initial_reviewer_id: str,
        escalation_wait_time_minutes: float,
        complexity_score: float = 0.5,
        initial_confidence: float = 0.5,
    ) -> EscalationEvent:
        """Record escalation event."""
        
        escalation_id = f"esc_{len(self.escalation_events) + 1:04d}"
        
        event = EscalationEvent(
            escalation_id=escalation_id,
            case_id=case_id,
            escalation_reason=escalation_reason,
            initial_decision_time=datetime.now().isoformat(),
            escalation_triggered_time=datetime.now().isoformat(),
            escalation_wait_time_minutes=escalation_wait_time_minutes,
            initial_reviewer_id=initial_reviewer_id,
            complexity_score=complexity_score,
            reviewer_confidence_initial=initial_confidence,
        )
        
        self.escalation_events.append(event)
        return event
    
    def resolve_escalation(
        self,
        escalation_id: str,
        final_decision: str,
        initial_overturned: bool = False,
        final_confidence: float = 0.5,
        user_satisfaction: float = 0.5,
    ) -> Optional[EscalationEvent]:
        """Record escalation resolution."""
        
        for event in self.escalation_events:
            if event.escalation_id == escalation_id:
                event.resolution_time = datetime.now().isoformat()
                event.initial_decision_overturned = initial_overturned
                event.final_decision = final_decision
                event.reviewer_confidence_final = final_confidence
                event.user_satisfaction_with_resolution = user_satisfaction
                
                # Calculate impact
                if initial_overturned:
                    event.system_credibility_impact = -0.1
                elif user_satisfaction > 0.7:
                    event.system_credibility_impact = 0.05
                
                return event
        
        return None
    
    def identify_friction_point(
        self,
        category: str,
        description: str,
        occurrences_per_day: float,
        affected_cases_pct: float,
        time_overhead_minutes: float,
        reviewer_frustration: float = 0.5,
    ) -> OperationalFrictionPoint:
        """Identify operational friction."""
        
        friction_id = f"fric_{len(self.friction_points) + 1:04d}"
        
        # Calculate cumulative waste
        cumulative_waste = occurrences_per_day * time_overhead_minutes
        
        # Determine severity
        if cumulative_waste > 120 or reviewer_frustration > 0.8:
            severity = "critical"
        elif cumulative_waste > 60 or reviewer_frustration > 0.6:
            severity = "high"
        elif cumulative_waste > 20 or reviewer_frustration > 0.4:
            severity = "medium"
        else:
            severity = "low"
        
        # Identify root causes
        root_causes = []
        if category == "human_effort":
            root_causes = ["Manual verification required", "Lack of automation"]
        elif category == "system_latency":
            root_causes = ["Slow queries", "Network delays"]
        elif category == "decision_complexity":
            root_causes = ["Ambiguous criteria", "Missing context"]
        
        # Suggest solutions
        solutions = self._suggest_solutions(category)
        
        friction = OperationalFrictionPoint(
            friction_id=friction_id,
            category=category,
            description=description,
            occurrences_per_day=occurrences_per_day,
            affected_cases_pct=affected_cases_pct,
            average_time_overhead_minutes=time_overhead_minutes,
            cumulative_time_waste_per_day=cumulative_waste,
            reviewer_frustration_factor=reviewer_frustration,
            severity=severity,
            cascading_impact=severity in ["high", "critical"],
            root_causes=root_causes,
            potential_solutions=solutions,
            solution_effort_hours=self._estimate_effort(category),
            solution_impact_reduction_pct=self._estimate_impact(category),
        )
        
        self.friction_points.append(friction)
        return friction
    
    def generate_friction_map(self) -> OperationalFrictionMap:
        """Generate operational friction map."""
        
        map_id = f"friction_map_{len(self.friction_maps) + 1:04d}"
        
        # Aggregate friction points
        friction_inventory = [
            {
                "category": f.category,
                "severity": f.severity,
                "occurrences": f.occurrences_per_day,
                "cumulative_waste": f.cumulative_time_waste_per_day,
            }
            for f in self.friction_points
        ]
        
        # Calculate total friction score
        total_friction = sum(
            {
                "critical": 40,
                "high": 20,
                "medium": 10,
                "low": 5,
            }.get(f.severity, 10)
            for f in self.friction_points
        )
        
        # Identify bottlenecks
        bottleneck_ops = sorted(
            [(f.category, f.cumulative_time_waste_per_day) for f in self.friction_points],
            key=lambda x: x[1],
            reverse=True,
        )[:3]
        
        # Identify systemic issues
        systemic_issues = []
        high_severity_count = sum(1 for f in self.friction_points if f.severity in ["high", "critical"])
        if high_severity_count > 3:
            systemic_issues.append("Multiple critical bottlenecks suggest systemic issues")
        
        high_frustration_count = sum(
            1 for f in self.friction_points if f.reviewer_frustration_factor > 0.7
        )
        if high_frustration_count > 2:
            systemic_issues.append("High reviewer frustration indicates process problems")
        
        # Build recommendations
        recommendations = []
        for friction in sorted(
            self.friction_points, key=lambda f: f.severity, reverse=True
        )[:5]:
            for solution in friction.potential_solutions[:1]:
                recommendations.append({
                    "friction_id": friction.friction_id,
                    "solution": solution,
                    "priority": friction.severity,
                    "effort_hours": friction.solution_effort_hours,
                    "expected_impact_pct": friction.solution_impact_reduction_pct,
                })
        
        # Calculate total improvement
        total_improvement = (
            sum(r["expected_impact_pct"] for r in recommendations) / len(recommendations)
            if recommendations
            else 0.0
        )
        
        friction_map = OperationalFrictionMap(
            map_id=map_id,
            measurement_period="weekly",
            friction_points=friction_inventory,
            total_friction_score=min(total_friction, 100),
            highest_impact_category=bottleneck_ops[0][0] if bottleneck_ops else "unknown",
            bottleneck_operations=[op[0] for op in bottleneck_ops],
            bottleneck_severity={op[0]: op[1] for op in bottleneck_ops},
            systemic_issues=systemic_issues,
            recommendations_by_priority=recommendations,
            estimated_total_improvement_pct=total_improvement,
        )
        
        self.friction_maps.append(friction_map)
        return friction_map
    
    # Helper methods
    def _suggest_solutions(self, category: str) -> list[str]:
        """Suggest solutions for friction category."""
        solutions = {
            "human_effort": [
                "Automate verification process",
                "Create review templates",
            ],
            "system_latency": [
                "Optimize queries",
                "Add caching",
            ],
            "decision_complexity": [
                "Clarify decision criteria",
                "Provide decision support",
            ],
            "coordination_needed": [
                "Implement workflow automation",
                "Create escalation procedures",
            ],
            "knowledge_gap": [
                "Add training materials",
                "Create knowledge base",
            ],
        }
        
        return solutions.get(category, [])
    
    def _estimate_effort(self, category: str) -> float:
        """Estimate effort to fix friction."""
        efforts = {
            "human_effort": 8.0,
            "system_latency": 12.0,
            "decision_complexity": 6.0,
            "coordination_needed": 4.0,
            "knowledge_gap": 3.0,
        }
        return efforts.get(category, 5.0)
    
    def _estimate_impact(self, category: str) -> float:
        """Estimate impact reduction from fixing friction."""
        impacts = {
            "human_effort": 70.0,
            "system_latency": 50.0,
            "decision_complexity": 60.0,
            "coordination_needed": 40.0,
            "knowledge_gap": 45.0,
        }
        return impacts.get(category, 50.0)
    
    def export_analytics(self, output_file: Path) -> None:
        """Export all analytics to JSON."""
        export_data = {
            "reviewer_fatigue_metrics": [asdict(m) for m in self.reviewer_fatigue_metrics],
            "trust_metrics": [asdict(m) for m in self.trust_metrics],
            "escalation_events": [asdict(e) for e in self.escalation_events],
            "friction_points": [asdict(f) for f in self.friction_points],
            "friction_maps": [asdict(m) for m in self.friction_maps],
            "export_time": datetime.now().isoformat(),
        }
        
        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2)
    
    def get_operational_summary(self) -> dict:
        """Get operational summary."""
        
        latest_fatigue = (
            self.reviewer_fatigue_metrics[-1]
            if self.reviewer_fatigue_metrics
            else None
        )
        latest_trust = self.trust_metrics[-1] if self.trust_metrics else None
        latest_friction_map = (
            self.friction_maps[-1] if self.friction_maps else None
        )
        
        return {
            "total_fatigue_measurements": len(self.reviewer_fatigue_metrics),
            "latest_average_fatigue_score": (
                latest_fatigue.fatigue_score if latest_fatigue else 0
            ),
            "reviewers_needing_break": (
                sum(1 for m in self.reviewer_fatigue_metrics if m.needs_break)
            ),
            "total_trust_measurements": len(self.trust_metrics),
            "latest_overall_trust_score": (
                latest_trust.overall_trust_score if latest_trust else 0
            ),
            "trust_trend": latest_trust.trust_direction if latest_trust else "unknown",
            "total_escalations": len(self.escalation_events),
            "escalations_overturned_pct": (
                sum(1 for e in self.escalation_events if e.initial_decision_overturned)
                / len(self.escalation_events)
                * 100
                if self.escalation_events
                else 0
            ),
            "critical_friction_points": sum(
                1 for f in self.friction_points if f.severity == "critical"
            ),
            "total_friction_score": (
                latest_friction_map.total_friction_score
                if latest_friction_map
                else 0
            ),
        }


if __name__ == "__main__":
    # Demo
    analyzer = TrustOperationalAnalyzer()
    
    # Measure reviewer fatigue
    analyzer.measure_reviewer_fatigue(
        reviewer_id="reviewer_001",
        reviews_per_day=25,
        avg_review_time_minutes=18,
        error_rate=0.08,
        decision_reversal_rate=0.05,
    )
    
    # Track trust trend
    analyzer.track_trust_trend(
        confidence_in_answers=0.78,
        trust_in_citations=0.72,
        trust_in_explainability=0.68,
    )
    
    # Record escalation
    analyzer.record_escalation_event(
        case_id="case_001",
        escalation_reason="reviewer_disagreement",
        initial_reviewer_id="reviewer_001",
        escalation_wait_time_minutes=45,
    )
    
    # Identify friction
    analyzer.identify_friction_point(
        category="citation_verification_effort",
        description="Manual citation verification is time-consuming",
        occurrences_per_day=12,
        affected_cases_pct=30,
        time_overhead_minutes=15,
    )
    
    # Generate friction map
    analyzer.generate_friction_map()
    
    # Print summary
    summary = analyzer.get_operational_summary()
    print(json.dumps(summary, indent=2))
