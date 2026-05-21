#!/usr/bin/env python3
"""
Pilot User Simulation - Real-World User Scenarios

Models real-world user behaviors and trust breakdowns:
- Confused user personas (overwhelmed, skeptical, detail-oriented)
- Trust breakdown scenarios (hallucinations, poor citations, contradictions)
- Citation misunderstanding patterns
- Reviewer disagreement escalation
- Friction surface identification
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional


class UserPersona(Enum):
    """Real user types encountered in pilot programs."""
    OVERWHELMED = "overwhelmed"  # Too much info, wants summaries
    SKEPTICAL = "skeptical"  # Doubts everything, needs proof
    DETAIL_FOCUSED = "detail_focused"  # Wants deep dives
    TIME_CONSTRAINED = "time_constrained"  # Skims quickly
    DOMAIN_EXPERT = "domain_expert"  # Knows field well, spots errors


class TrustBreakdownType(Enum):
    """Patterns of trust breakdown."""
    HALLUCINATION = "hallucination"  # Answer contradicts sources
    POOR_CITATION = "poor_citation"  # Citation doesn't support claim
    MISSING_NUANCE = "missing_nuance"  # Oversimplified
    CONTEXT_CONFUSION = "context_confusion"  # Wrong context retrieved
    CONFIDENCE_MISMATCH = "confidence_mismatch"  # High confidence, low accuracy
    CONTRADICTORY_SOURCES = "contradictory_sources"  # Sources conflict
    OUTDATED_EVIDENCE = "outdated_evidence"  # Using old information


class CitationMisunderstanding(Enum):
    """How users misunderstand citations."""
    CITATION_NOT_FOUND = "citation_not_found"  # Can't locate cited text
    CONTEXT_STRIPPED = "context_stripped"  # Citation out of context
    TRUNCATED_EVIDENCE = "truncated_evidence"  # Important details missing
    MULTIPLE_INTERPRETATIONS = "multiple_interpretations"  # Ambiguous
    WEAK_RELEVANCE = "weak_relevance"  # Citation loosely related


class ReviewerDisagreementReason(Enum):
    """Why reviewers disagree."""
    QUALITY_THRESHOLD = "quality_threshold"  # Different standards
    DOMAIN_EXPERTISE = "domain_expertise"  # Experts vs non-experts
    RISK_TOLERANCE = "risk_tolerance"  # Conservative vs permissive
    CITATION_STRICTNESS = "citation_strictness"  # How strict on citations
    CONTEXT_INTERPRETATION = "context_interpretation"  # Different reads


class OperationalFrictionType(Enum):
    """Operational friction points."""
    REVIEW_TIME_BOTTLENECK = "review_time_bottleneck"
    CITATION_VERIFICATION_EFFORT = "citation_verification_effort"
    CONTEXT_SEARCH_INEFFICIENCY = "context_search_inefficiency"
    DISAGREEMENT_RESOLUTION = "disagreement_resolution"
    ESCALATION_QUEUE = "escalation_queue"


@dataclass
class ConfusedUserScenario:
    """Scenario of a confused user interacting with the system."""
    scenario_id: str
    persona: str  # UserPersona enum value
    query: str
    answer: str
    citations: list[dict]  # [{text, source, relevance}]
    
    # Confusion patterns
    confusion_triggers: list[str] = field(default_factory=list)
    likely_misunderstandings: list[dict] = field(default_factory=list)
    information_overload_signals: list[str] = field(default_factory=list)
    trust_repair_needed: bool = False
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    tested: bool = False


@dataclass
class TrustBreakdown:
    """Documented trust breakdown event."""
    breakdown_id: str
    type: str  # TrustBreakdownType
    severity: str  # "low", "medium", "high", "critical"
    triggered_by: str  # what caused it
    
    answer_text: str
    supporting_evidence: list[str]
    user_perception: str  # what user thought happened
    actual_issue: str  # what really happened
    
    # Impact metrics
    user_confidence_drop: float = 0.0  # 0-100 percentage points
    escalation_likelihood: float = 0.0  # 0-1 probability
    repair_difficulty: str = "moderate"  # "easy", "moderate", "hard"
    
    recovery_actions: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class CitationMisunderstandingEvent:
    """User failure to understand a citation."""
    event_id: str
    citation_text: str
    citation_source: str
    misunderstanding_type: str  # CitationMisunderstanding enum
    
    user_expectation: str  # what they thought it meant
    actual_meaning: str  # what it actually means
    
    # User feedback
    user_feedback: Optional[str] = None
    resolution_provided: Optional[str] = None
    
    # Metrics
    time_to_realize_misunderstanding: int = 0  # seconds
    impact_on_decision: str = ""  # "high", "medium", "low"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ReviewerDisagreement:
    """Documented reviewer disagreement."""
    disagreement_id: str
    answer_id: str
    reviewer_1_decision: str  # "approve", "flag", "reject"
    reviewer_2_decision: str
    
    reason_for_disagreement: str  # ReviewerDisagreementReason
    reviewer_1_reasoning: str
    reviewer_2_reasoning: str
    
    # Quality metrics
    reviewer_1_confidence: float  # 0-1
    reviewer_2_confidence: float  # 0-1
    
    # Resolution
    escalation_needed: bool = False
    escalation_reason: Optional[str] = None
    final_decision: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class OperationalFrictionPoint:
    """Identified operational friction."""
    friction_id: str
    type: str  # OperationalFrictionType
    description: str
    affected_users: int
    
    # Metrics
    average_time_impact: float = 0.0  # seconds added per operation
    reviewer_fatigue_factor: float = 0.0  # 0-1
    error_rate_increase: float = 0.0  # percentage
    
    # Severity
    severity: str = "medium"  # "low", "medium", "high", "critical"
    repeatable: bool = False
    
    # Resolution
    potential_fixes: list[str] = field(default_factory=list)
    estimated_resolution_effort: str = ""  # hours
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class PilotUserSimulator:
    """Simulates real user interactions and generates scenarios."""
    
    def __init__(self):
        self.scenarios: list[ConfusedUserScenario] = []
        self.breakdowns: list[TrustBreakdown] = []
        self.misunderstandings: list[CitationMisunderstandingEvent] = []
        self.disagreements: list[ReviewerDisagreement] = []
        self.friction_points: list[OperationalFrictionPoint] = []
    
    def generate_confused_user_scenario(
        self,
        persona: str,
        query: str,
        answer: str,
        citations: list[dict],
        complexity_level: str = "medium",  # low, medium, high
    ) -> ConfusedUserScenario:
        """Generate a confused user scenario."""
        
        scenario_id = f"scenario_{len(self.scenarios) + 1:04d}"
        scenario = ConfusedUserScenario(
            scenario_id=scenario_id,
            persona=persona,
            query=query,
            answer=answer,
            citations=citations,
        )
        
        # Identify confusion triggers
        if persona == "overwhelmed":
            scenario.confusion_triggers = self._identify_overwhelm_triggers(answer)
            scenario.information_overload_signals = ["too_long", "too_technical"]
        elif persona == "skeptical":
            scenario.confusion_triggers = ["insufficient_evidence", "weak_citations"]
            scenario.likely_misunderstandings = [
                {"concern": "unverified_claim", "risk": "high"}
            ]
        elif persona == "time_constrained":
            scenario.confusion_triggers = ["no_summary", "buried_conclusion"]
            scenario.information_overload_signals = ["scanning_only"]
        
        # Assess if trust repair is needed
        scenario.trust_repair_needed = len(scenario.confusion_triggers) > 2
        
        self.scenarios.append(scenario)
        return scenario
    
    def generate_trust_breakdown(
        self,
        breakdown_type: str,
        answer: str,
        citations: list[str],
        severity: str = "medium",
    ) -> TrustBreakdown:
        """Generate a trust breakdown scenario."""
        
        breakdown_id = f"breakdown_{len(self.breakdowns) + 1:04d}"
        
        # Simulate breakdown
        breakdown = TrustBreakdown(
            breakdown_id=breakdown_id,
            type=breakdown_type,
            severity=severity,
            triggered_by=self._identify_trigger(breakdown_type, answer, citations),
            answer_text=answer[:200],
            supporting_evidence=citations,
            user_perception=self._simulate_user_perception(breakdown_type),
            actual_issue=self._identify_actual_issue(breakdown_type, answer, citations),
        )
        
        # Calculate impact
        breakdown.user_confidence_drop = self._calculate_confidence_drop(severity)
        breakdown.escalation_likelihood = self._calculate_escalation_likelihood(
            breakdown_type, severity
        )
        
        # Suggest recovery actions
        breakdown.recovery_actions = self._suggest_recovery_actions(breakdown_type)
        
        self.breakdowns.append(breakdown)
        return breakdown
    
    def generate_citation_misunderstanding(
        self,
        citation_text: str,
        citation_source: str,
        misunderstanding_type: str,
    ) -> CitationMisunderstandingEvent:
        """Generate a citation misunderstanding event."""
        
        event_id = f"misunderstand_{len(self.misunderstandings) + 1:04d}"
        
        event = CitationMisunderstandingEvent(
            event_id=event_id,
            citation_text=citation_text[:100],
            citation_source=citation_source,
            misunderstanding_type=misunderstanding_type,
            user_expectation=self._simulate_user_expectation(misunderstanding_type),
            actual_meaning=self._explain_actual_meaning(citation_text),
        )
        
        # Calculate impact
        event.time_to_realize_misunderstanding = random.randint(30, 600)
        event.impact_on_decision = (
            "high" if misunderstanding_type == "context_stripped" else "medium"
        )
        
        self.misunderstandings.append(event)
        return event
    
    def simulate_reviewer_disagreement(
        self,
        answer_id: str,
        quality_score: float,
        reviewer_1_expertise: str = "intermediate",
        reviewer_2_expertise: str = "expert",
    ) -> ReviewerDisagreement:
        """Simulate reviewer disagreement."""
        
        disagreement_id = f"disagree_{len(self.disagreements) + 1:04d}"
        
        # Simulate decisions based on expertise
        reviewer_1_decision, conf1 = self._simulate_reviewer_decision(
            quality_score, reviewer_1_expertise
        )
        reviewer_2_decision, conf2 = self._simulate_reviewer_decision(
            quality_score, reviewer_2_expertise
        )
        
        disagreement = ReviewerDisagreement(
            disagreement_id=disagreement_id,
            answer_id=answer_id,
            reviewer_1_decision=reviewer_1_decision,
            reviewer_2_decision=reviewer_2_decision,
            reason_for_disagreement=self._identify_disagreement_reason(
                reviewer_1_expertise, reviewer_2_expertise
            ),
            reviewer_1_reasoning="Prioritizes speed and general quality",
            reviewer_2_reasoning="Requires strict citation adherence",
            reviewer_1_confidence=conf1,
            reviewer_2_confidence=conf2,
        )
        
        # Check if escalation needed
        disagreement.escalation_needed = reviewer_1_decision != reviewer_2_decision
        
        if disagreement.escalation_needed:
            disagreement.escalation_reason = "Reviewer disagreement on quality threshold"
        
        self.disagreements.append(disagreement)
        return disagreement
    
    def identify_operational_friction(
        self,
        friction_type: str,
        affected_users: int,
        description: str = "",
    ) -> OperationalFrictionPoint:
        """Identify operational friction points."""
        
        friction_id = f"friction_{len(self.friction_points) + 1:04d}"
        
        friction = OperationalFrictionPoint(
            friction_id=friction_id,
            type=friction_type,
            description=description or self._describe_friction_type(friction_type),
            affected_users=affected_users,
        )
        
        # Calculate metrics
        friction.average_time_impact = self._calculate_time_impact(friction_type)
        friction.reviewer_fatigue_factor = self._calculate_fatigue_factor(friction_type)
        friction.error_rate_increase = random.uniform(2, 15)
        
        # Determine severity
        friction.severity = self._assess_friction_severity(
            friction.average_time_impact, affected_users
        )
        friction.repeatable = friction_type in [
            "citation_verification_effort",
            "disagreement_resolution",
        ]
        
        # Suggest fixes
        friction.potential_fixes = self._suggest_friction_fixes(friction_type)
        friction.estimated_resolution_effort = self._estimate_resolution_effort(
            friction_type
        )
        
        self.friction_points.append(friction)
        return friction
    
    # Helper methods
    def _identify_overwhelm_triggers(self, answer: str) -> list[str]:
        """Identify what overwhelms users."""
        triggers = []
        word_count = len(answer.split())
        
        if word_count > 500:
            triggers.append("excessive_length")
        if answer.count("technical_term") > 3:
            triggers.append("high_technical_density")
        if answer.count("\n") < 3:
            triggers.append("no_visual_breaks")
        
        return triggers
    
    def _identify_trigger(
        self, breakdown_type: str, answer: str, citations: list[str]
    ) -> str:
        """Identify what triggered breakdown."""
        if breakdown_type == "hallucination":
            return "Answer contains unsupported claims"
        elif breakdown_type == "poor_citation":
            return "Citations don't support claims"
        elif breakdown_type == "context_confusion":
            return "Retrieved context doesn't match query intent"
        return "Unknown trigger"
    
    def _simulate_user_perception(self, breakdown_type: str) -> str:
        """Simulate what user perceived."""
        perceptions = {
            "hallucination": "System made something up",
            "poor_citation": "Citation was misleading",
            "missing_nuance": "Answer was too simplistic",
            "context_confusion": "Wrong information retrieved",
        }
        return perceptions.get(breakdown_type, "Something went wrong")
    
    def _identify_actual_issue(
        self, breakdown_type: str, answer: str, citations: list[str]
    ) -> str:
        """Identify what actually happened."""
        if breakdown_type == "hallucination":
            return "LLM inferred beyond training data"
        elif breakdown_type == "poor_citation":
            return "Citation too loosely related to claim"
        return "Analysis issue"
    
    def _calculate_confidence_drop(self, severity: str) -> float:
        """Calculate confidence drop from breakdown."""
        drops = {"low": 10, "medium": 35, "high": 65, "critical": 95}
        return float(drops.get(severity, 20))
    
    def _calculate_escalation_likelihood(
        self, breakdown_type: str, severity: str
    ) -> float:
        """Calculate escalation likelihood."""
        base_likelihood = {"high": 0.8, "critical": 0.95}.get(severity, 0.4)
        if breakdown_type == "hallucination":
            base_likelihood += 0.15
        return min(base_likelihood, 1.0)
    
    def _suggest_recovery_actions(self, breakdown_type: str) -> list[str]:
        """Suggest how to recover trust."""
        actions = {
            "hallucination": ["Verify with multiple sources", "Acknowledge uncertainty"],
            "poor_citation": ["Provide stronger citations", "Add evidence summary"],
            "context_confusion": ["Clarify context retrieval", "Show reasoning"],
        }
        return actions.get(breakdown_type, ["Review and clarify"])
    
    def _simulate_user_expectation(self, misunderstanding_type: str) -> str:
        """Simulate what user expected the citation to mean."""
        if misunderstanding_type == "context_stripped":
            return "Citation proves entire claim"
        elif misunderstanding_type == "truncated_evidence":
            return "Citation has complete information"
        return "Citation fully explains concept"
    
    def _explain_actual_meaning(self, citation_text: str) -> str:
        """Explain what citation actually means."""
        return f"Partial evidence: {citation_text[:80]}... (more context needed)"
    
    def _simulate_reviewer_decision(
        self, quality_score: float, expertise: str
    ) -> tuple[str, float]:
        """Simulate reviewer decision based on expertise."""
        threshold = 0.75 if expertise == "expert" else 0.65
        confidence = quality_score if expertise == "expert" else (quality_score * 0.8)
        
        if quality_score > threshold:
            return "approve", min(confidence, 0.95)
        elif quality_score > (threshold * 0.8):
            return "flag", min(confidence * 0.7, 0.85)
        else:
            return "reject", min(confidence * 0.6, 0.75)
    
    def _identify_disagreement_reason(
        self, expertise_1: str, expertise_2: str
    ) -> str:
        """Identify why reviewers disagree."""
        if expertise_1 != expertise_2:
            return "domain_expertise"
        return "citation_strictness"
    
    def _describe_friction_type(self, friction_type: str) -> str:
        """Describe what a friction type means."""
        descriptions = {
            "review_time_bottleneck": "Review process takes too long",
            "citation_verification_effort": "Verifying citations is labor-intensive",
            "context_search_inefficiency": "Finding right context is inefficient",
            "disagreement_resolution": "Resolving reviewer disagreement is difficult",
        }
        return descriptions.get(friction_type, "Operational friction detected")
    
    def _calculate_time_impact(self, friction_type: str) -> float:
        """Calculate time impact in seconds."""
        impacts = {
            "review_time_bottleneck": 300,
            "citation_verification_effort": 180,
            "context_search_inefficiency": 60,
            "disagreement_resolution": 600,
        }
        return float(impacts.get(friction_type, 120))
    
    def _calculate_fatigue_factor(self, friction_type: str) -> float:
        """Calculate reviewer fatigue factor."""
        factors = {
            "review_time_bottleneck": 0.7,
            "disagreement_resolution": 0.85,
            "citation_verification_effort": 0.6,
        }
        return factors.get(friction_type, 0.3)
    
    def _assess_friction_severity(
        self, time_impact: float, affected_users: int
    ) -> str:
        """Assess friction severity."""
        total_impact = (time_impact / 60) * affected_users  # minutes per day
        
        if total_impact > 1000:
            return "critical"
        elif total_impact > 500:
            return "high"
        elif total_impact > 100:
            return "medium"
        return "low"
    
    def _suggest_friction_fixes(self, friction_type: str) -> list[str]:
        """Suggest fixes for friction."""
        fixes = {
            "review_time_bottleneck": [
                "Implement automated quality checks",
                "Create review templates",
            ],
            "citation_verification_effort": [
                "Add one-click verification",
                "Auto-highlight verifiable claims",
            ],
            "context_search_inefficiency": ["Improve retrieval ranking"],
            "disagreement_resolution": [
                "Define clearer standards",
                "Provide consensus tools",
            ],
        }
        return fixes.get(friction_type, [])
    
    def _estimate_resolution_effort(self, friction_type: str) -> str:
        """Estimate effort to fix friction."""
        estimates = {
            "review_time_bottleneck": "4-8 hours",
            "citation_verification_effort": "2-4 hours",
            "context_search_inefficiency": "8-16 hours",
            "disagreement_resolution": "6-12 hours",
        }
        return estimates.get(friction_type, "2-4 hours")
    
    def export_scenarios(self, output_file: Path) -> None:
        """Export all scenarios to JSON."""
        export_data = {
            "scenarios": [asdict(s) for s in self.scenarios],
            "breakdowns": [asdict(b) for b in self.breakdowns],
            "misunderstandings": [asdict(m) for m in self.misunderstandings],
            "disagreements": [asdict(d) for d in self.disagreements],
            "friction_points": [asdict(f) for f in self.friction_points],
            "export_time": datetime.now().isoformat(),
        }
        
        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2)
    
    def get_summary_statistics(self) -> dict:
        """Get summary statistics."""
        return {
            "total_scenarios": len(self.scenarios),
            "total_breakdowns": len(self.breakdowns),
            "total_misunderstandings": len(self.misunderstandings),
            "total_disagreements": len(self.disagreements),
            "total_friction_points": len(self.friction_points),
            "average_confidence_drop": (
                sum(b.user_confidence_drop for b in self.breakdowns)
                / len(self.breakdowns)
                if self.breakdowns
                else 0
            ),
            "escalation_rate": (
                sum(1 for d in self.disagreements if d.escalation_needed)
                / len(self.disagreements)
                * 100
                if self.disagreements
                else 0
            ),
            "critical_friction_count": sum(
                1 for f in self.friction_points if f.severity == "critical"
            ),
        }


if __name__ == "__main__":
    # Demo
    simulator = PilotUserSimulator()
    
    # Generate sample scenarios
    simulator.generate_confused_user_scenario(
        persona="overwhelmed",
        query="What are the symptoms of COVID-19?",
        answer="COVID-19 presents with fever, cough, and fatigue. "
        "Severe cases involve pneumonia and respiratory distress.",
        citations=[
            {"text": "Fever (78%)", "source": "WHO"},
            {"text": "Cough (59%)", "source": "CDC"},
        ],
    )
    
    # Generate trust breakdowns
    simulator.generate_trust_breakdown(
        breakdown_type="poor_citation",
        answer="The system claims X based on evidence Y",
        citations=["Loosely related source"],
        severity="high",
    )
    
    # Generate disagreement
    simulator.simulate_reviewer_disagreement(
        answer_id="ans_001", quality_score=0.72
    )
    
    # Identify friction
    simulator.identify_operational_friction(
        friction_type="citation_verification_effort",
        affected_users=12,
    )
    
    # Print summary
    stats = simulator.get_summary_statistics()
    print(json.dumps(stats, indent=2))
