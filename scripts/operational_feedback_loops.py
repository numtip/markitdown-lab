"""
Operational Feedback Loops

Real-world feedback integration:
- Reviewer feedback analytics
- False positive tracking
- Retrieval correction workflows
- Audit resolution tracking
"""

import sqlite3
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum


class FeedbackType(Enum):
    """Types of operational feedback"""
    REVIEWER_REJECTION = "reviewer_rejection"
    FALSE_POSITIVE = "false_positive"
    FALSE_NEGATIVE = "false_negative"
    RETRIEVAL_MISS = "retrieval_miss"
    RETRIEVAL_WRONG_RANK = "retrieval_wrong_rank"
    CITATION_ERROR = "citation_error"
    HALLUCINATION = "hallucination"
    UNCLEAR = "unclear"


class ResolutionStatus(Enum):
    """Feedback resolution status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    WONT_FIX = "wont_fix"
    DUPLICATE = "duplicate"


@dataclass
class ReviewerFeedback:
    """Individual reviewer feedback"""
    timestamp: str
    feedback_id: str
    chunk_id: int
    reviewer_id: str
    feedback_type: str
    severity: str  # low, medium, high
    description: str
    suggested_fix: Optional[str] = None
    is_systematic: bool = False  # Pattern or one-off?


@dataclass
class FalsePositiveIncident:
    """False positive tracking"""
    timestamp: str
    incident_id: str
    chunk_id: int
    flagged_reason: str
    actual_result: str
    impact: str  # low, medium, high
    root_cause: Optional[str] = None
    prevented_by_mechanism: Optional[str] = None


@dataclass
class RetrievalCorrection:
    """Retrieval ranking correction feedback"""
    timestamp: str
    correction_id: str
    query: str
    returned_chunk_id: int
    returned_rank: int
    correct_chunk_id: int
    correct_rank: int
    reason: str
    relevance_gap: float  # Difference in relevance


@dataclass
class AuditResolution:
    """Audit finding resolution tracking"""
    timestamp: str
    audit_id: str
    finding_description: str
    resolution_status: str
    resolved_at: Optional[str] = None
    resolution_method: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class FeedbackTrend:
    """Trend analysis of feedback"""
    time_period: str  # "daily", "weekly", "monthly"
    feedback_type: str
    count: int
    trend: str  # "increasing", "decreasing", "stable"
    trend_percent: float  # % change
    top_severity: str


@dataclass
class FeedbackAnalysisSummary:
    """Complete feedback analysis"""
    analysis_timestamp: str
    time_range_hours: int
    total_feedback_items: int
    by_type: Dict[str, int]
    by_severity: Dict[str, int]
    false_positive_rate: float
    resolution_rate: float
    avg_resolution_time_hours: float
    trending_issues: List[str]


class ReviewerFeedbackAnalyzer:
    """Track and analyze reviewer feedback"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.feedback_items: List[ReviewerFeedback] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create feedback tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviewer_feedback (
                timestamp TEXT,
                feedback_id TEXT PRIMARY KEY,
                chunk_id INTEGER,
                reviewer_id TEXT,
                feedback_type TEXT,
                severity TEXT,
                description TEXT,
                suggested_fix TEXT,
                is_systematic INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def record_feedback(self, chunk_id: int, reviewer_id: str,
                       feedback_type: str, severity: str, description: str,
                       suggested_fix: str = None, is_systematic: bool = False) -> ReviewerFeedback:
        """Record reviewer feedback"""
        feedback_id = f"fb_{chunk_id}_{reviewer_id}_{int(datetime.now().timestamp())}"

        feedback = ReviewerFeedback(
            timestamp=datetime.now().isoformat(),
            feedback_id=feedback_id,
            chunk_id=chunk_id,
            reviewer_id=reviewer_id,
            feedback_type=feedback_type,
            severity=severity,
            description=description,
            suggested_fix=suggested_fix,
            is_systematic=is_systematic,
        )

        self.feedback_items.append(feedback)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO reviewer_feedback VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (feedback.timestamp, feedback.feedback_id, feedback.chunk_id,
              feedback.reviewer_id, feedback.feedback_type, feedback.severity,
              feedback.description, feedback.suggested_fix, int(feedback.is_systematic)))
        conn.commit()
        conn.close()

        return feedback

    def get_feedback_by_type(self, feedback_type: str) -> List[ReviewerFeedback]:
        """Get feedback of specific type"""
        return [f for f in self.feedback_items if f.feedback_type == feedback_type]

    def get_feedback_by_reviewer(self, reviewer_id: str) -> List[ReviewerFeedback]:
        """Get feedback from specific reviewer"""
        return [f for f in self.feedback_items if f.reviewer_id == reviewer_id]

    def get_systematic_issues(self) -> List[ReviewerFeedback]:
        """Get systematic (pattern) issues"""
        return [f for f in self.feedback_items if f.is_systematic]

    def analyze_trends(self, hours: int = 24) -> Dict:
        """Analyze feedback trends"""
        cutoff = datetime.now() - timedelta(hours=hours)

        recent_feedback = [
            f for f in self.feedback_items
            if datetime.fromisoformat(f.timestamp) > cutoff
        ]

        # By type
        by_type = {}
        for feedback in recent_feedback:
            by_type[feedback.feedback_type] = by_type.get(feedback.feedback_type, 0) + 1

        # By severity
        by_severity = {}
        for feedback in recent_feedback:
            by_severity[feedback.severity] = by_severity.get(feedback.severity, 0) + 1

        # Trending types
        trending = sorted(by_type.items(), key=lambda x: x[1], reverse=True)[:3]

        return {
            "period_hours": hours,
            "total_feedback": len(recent_feedback),
            "by_type": by_type,
            "by_severity": by_severity,
            "top_issues": [t[0] for t in trending],
            "systematic_issues": len(self.get_systematic_issues()),
        }


class FalsePositiveTracker:
    """Track and analyze false positives"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.incidents: List[FalsePositiveIncident] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create false positive tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS false_positive_incidents (
                timestamp TEXT,
                incident_id TEXT PRIMARY KEY,
                chunk_id INTEGER,
                flagged_reason TEXT,
                actual_result TEXT,
                impact TEXT,
                root_cause TEXT,
                prevented_by TEXT
            )
        """)
        conn.commit()
        conn.close()

    def record_false_positive(self, chunk_id: int, flagged_reason: str,
                             actual_result: str, impact: str,
                             root_cause: str = None,
                             prevented_by: str = None) -> FalsePositiveIncident:
        """Record false positive incident"""
        incident_id = f"fp_{chunk_id}_{int(datetime.now().timestamp())}"

        incident = FalsePositiveIncident(
            timestamp=datetime.now().isoformat(),
            incident_id=incident_id,
            chunk_id=chunk_id,
            flagged_reason=flagged_reason,
            actual_result=actual_result,
            impact=impact,
            root_cause=root_cause,
            prevented_by_mechanism=prevented_by,
        )

        self.incidents.append(incident)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO false_positive_incidents VALUES
            (?, ?, ?, ?, ?, ?, ?, ?)
        """, (incident.timestamp, incident.incident_id, incident.chunk_id,
              incident.flagged_reason, incident.actual_result, incident.impact,
              incident.root_cause, incident.prevented_by_mechanism))
        conn.commit()
        conn.close()

        return incident

    def get_fp_rate(self) -> float:
        """Get false positive rate"""
        if not self.incidents:
            return 0.0

        # Estimate based on incidents in last 24h
        cutoff = datetime.now() - timedelta(hours=24)
        recent_fps = [
            i for i in self.incidents
            if datetime.fromisoformat(i.timestamp) > cutoff
        ]

        # Assume ~5000 chunks processed in 24h typical
        return len(recent_fps) / 5000.0 if len(recent_fps) > 0 else 0.0

    def get_high_impact_fps(self) -> List[FalsePositiveIncident]:
        """Get high-impact false positives"""
        return [i for i in self.incidents if i.impact == "high"]

    def get_root_causes(self) -> Dict[str, int]:
        """Analyze root causes"""
        causes = {}
        for incident in self.incidents:
            if incident.root_cause:
                causes[incident.root_cause] = causes.get(incident.root_cause, 0) + 1
        return causes


class RetrievalCorrectionTracker:
    """Track retrieval ranking corrections"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.corrections: List[RetrievalCorrection] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create correction tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS retrieval_corrections (
                timestamp TEXT,
                correction_id TEXT PRIMARY KEY,
                query TEXT,
                returned_chunk_id INTEGER,
                returned_rank INTEGER,
                correct_chunk_id INTEGER,
                correct_rank INTEGER,
                reason TEXT,
                relevance_gap REAL
            )
        """)
        conn.commit()
        conn.close()

    def record_correction(self, query: str, returned_chunk_id: int,
                         returned_rank: int, correct_chunk_id: int,
                         correct_rank: int, reason: str,
                         relevance_gap: float = 0.0) -> RetrievalCorrection:
        """Record retrieval correction"""
        correction_id = f"rc_{int(datetime.now().timestamp())}_{returned_chunk_id}"

        correction = RetrievalCorrection(
            timestamp=datetime.now().isoformat(),
            correction_id=correction_id,
            query=query,
            returned_chunk_id=returned_chunk_id,
            returned_rank=returned_rank,
            correct_chunk_id=correct_chunk_id,
            correct_rank=correct_rank,
            reason=reason,
            relevance_gap=relevance_gap,
        )

        self.corrections.append(correction)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO retrieval_corrections VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (correction.timestamp, correction.correction_id, correction.query,
              correction.returned_chunk_id, correction.returned_rank,
              correction.correct_chunk_id, correction.correct_rank,
              correction.reason, correction.relevance_gap))
        conn.commit()
        conn.close()

        return correction

    def get_correction_rate(self) -> float:
        """Get retrieval correction rate"""
        if not self.corrections:
            return 0.0

        # Estimate based on corrections in last 24h
        cutoff = datetime.now() - timedelta(hours=24)
        recent_corrections = [
            c for c in self.corrections
            if datetime.fromisoformat(c.timestamp) > cutoff
        ]

        # Assume ~1000 queries in 24h
        return len(recent_corrections) / 1000.0 if len(recent_corrections) > 0 else 0.0

    def get_common_reasons(self) -> Dict[str, int]:
        """Get common correction reasons"""
        reasons = {}
        for correction in self.corrections:
            reasons[correction.reason] = reasons.get(correction.reason, 0) + 1
        return reasons

    def get_avg_rank_gap(self) -> float:
        """Get average rank gap between returned and correct"""
        if not self.corrections:
            return 0.0

        total_gap = sum(
            abs(c.correct_rank - c.returned_rank)
            for c in self.corrections
        )
        return total_gap / len(self.corrections)


class AuditResolutionTracker:
    """Track audit finding resolutions"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.resolutions: List[AuditResolution] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create audit resolution tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_resolutions (
                timestamp TEXT,
                audit_id TEXT PRIMARY KEY,
                finding_description TEXT,
                resolution_status TEXT,
                resolved_at TEXT,
                resolution_method TEXT,
                notes TEXT
            )
        """)
        conn.commit()
        conn.close()

    def record_finding(self, finding_description: str) -> AuditResolution:
        """Record new audit finding"""
        audit_id = f"audit_{int(datetime.now().timestamp())}"

        resolution = AuditResolution(
            timestamp=datetime.now().isoformat(),
            audit_id=audit_id,
            finding_description=finding_description,
            resolution_status=ResolutionStatus.PENDING.value,
        )

        self.resolutions.append(resolution)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO audit_resolutions VALUES
            (?, ?, ?, ?, ?, ?, ?)
        """, (resolution.timestamp, resolution.audit_id,
              resolution.finding_description, resolution.resolution_status,
              resolution.resolved_at, resolution.resolution_method,
              resolution.notes))
        conn.commit()
        conn.close()

        return resolution

    def resolve_finding(self, audit_id: str, method: str, notes: str = None) -> AuditResolution:
        """Mark finding as resolved"""
        for resolution in self.resolutions:
            if resolution.audit_id == audit_id:
                resolution.resolution_status = ResolutionStatus.RESOLVED.value
                resolution.resolved_at = datetime.now().isoformat()
                resolution.resolution_method = method
                resolution.notes = notes

                # Update DB
                conn = sqlite3.connect(self.db_path)
                conn.execute("""
                    UPDATE audit_resolutions
                    SET resolution_status = ?, resolved_at = ?,
                        resolution_method = ?, notes = ?
                    WHERE audit_id = ?
                """, (resolution.resolution_status, resolution.resolved_at,
                      resolution.resolution_method, resolution.notes, audit_id))
                conn.commit()
                conn.close()

                return resolution

        return None

    def get_resolution_rate(self) -> float:
        """Get audit resolution rate"""
        if not self.resolutions:
            return 0.0

        resolved = len([r for r in self.resolutions
                       if r.resolution_status == ResolutionStatus.RESOLVED.value])
        return resolved / len(self.resolutions)

    def get_avg_resolution_time(self) -> float:
        """Get average time to resolution in hours"""
        times = []

        for resolution in self.resolutions:
            if (resolution.resolved_at and
                resolution.resolution_status == ResolutionStatus.RESOLVED.value):
                resolved = datetime.fromisoformat(resolution.resolved_at)
                created = datetime.fromisoformat(resolution.timestamp)
                delta = (resolved - created).total_seconds() / 3600
                times.append(delta)

        return sum(times) / len(times) if times else 0.0


class OperationalFeedbackEngine:
    """Master feedback loop orchestration"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.feedback_analyzer = ReviewerFeedbackAnalyzer(db_path)
        self.fp_tracker = FalsePositiveTracker(db_path)
        self.retrieval_corrector = RetrievalCorrectionTracker(db_path)
        self.audit_tracker = AuditResolutionTracker(db_path)

    def generate_feedback_summary(self, hours: int = 24) -> FeedbackAnalysisSummary:
        """Generate comprehensive feedback analysis"""
        feedback_trends = self.feedback_analyzer.analyze_trends(hours)
        fp_rate = self.fp_tracker.get_fp_rate()
        correction_rate = self.retrieval_corrector.get_correction_rate()
        resolution_rate = self.audit_tracker.get_resolution_rate()
        avg_resolution_time = self.audit_tracker.get_avg_resolution_time()

        # Compile trending issues
        trending = []
        if self.fp_tracker.get_high_impact_fps():
            trending.append("high_impact_false_positives")
        if self.retrieval_corrector.get_common_reasons():
            trending.append("retrieval_ranking_issues")
        fp_causes = self.fp_tracker.get_root_causes()
        if fp_causes:
            top_cause = max(fp_causes, key=fp_causes.get)
            trending.append(f"false_positive_cause: {top_cause}")

        summary = FeedbackAnalysisSummary(
            analysis_timestamp=datetime.now().isoformat(),
            time_range_hours=hours,
            total_feedback_items=feedback_trends["total_feedback"],
            by_type=feedback_trends["by_type"],
            by_severity=feedback_trends["by_severity"],
            false_positive_rate=fp_rate,
            resolution_rate=resolution_rate,
            avg_resolution_time_hours=avg_resolution_time,
            trending_issues=trending,
        )

        return summary

    def get_action_items(self) -> List[Dict]:
        """Generate action items from feedback"""
        actions = []

        # High-impact false positives
        high_fps = self.fp_tracker.get_high_impact_fps()
        if high_fps:
            actions.append({
                "priority": "high",
                "type": "investigate_false_positives",
                "count": len(high_fps),
                "recommendation": "Review flagging mechanism",
            })

        # Retrieval corrections
        if self.retrieval_corrector.corrections:
            avg_gap = self.retrieval_corrector.get_avg_rank_gap()
            if avg_gap > 2:
                actions.append({
                    "priority": "high",
                    "type": "retrieval_ranking_tuning",
                    "avg_rank_gap": avg_gap,
                    "recommendation": "Adjust ranking weights",
                })

        # Unresolved audits
        pending = [r for r in self.audit_tracker.resolutions
                  if r.resolution_status == ResolutionStatus.PENDING.value]
        if pending:
            actions.append({
                "priority": "medium",
                "type": "audit_resolution",
                "count": len(pending),
                "recommendation": "Follow up on pending findings",
            })

        # Systematic issues
        systematic = self.feedback_analyzer.get_systematic_issues()
        if systematic:
            actions.append({
                "priority": "high",
                "type": "systematic_issue",
                "count": len(systematic),
                "recommendation": "Address pattern issues in system",
            })

        return actions
