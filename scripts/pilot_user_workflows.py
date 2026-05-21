"""
Pilot User Workflows - Real reviewer sessions, conflicts, fatigue tracking, trust scoring.

Tracks:
- Real reviewer sessions with timing and behavior patterns
- Approval conflict detection (disagreements between reviewers)
- Reviewer fatigue indicators (performance degradation over time)
- Trust scoring based on accuracy, consistency, and performance
"""

import sqlite3
import json
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path


class ReviewerTrustLevel(Enum):
    """Reviewer trust classification."""
    EXPERT = "expert"          # 95%+ accuracy, trusted
    TRUSTED = "trusted"        # 90%+ accuracy, good performer
    STANDARD = "standard"      # 80%+ accuracy, normal
    DEVELOPING = "developing"  # 70%+ accuracy, needs training
    AT_RISK = "at_risk"       # <70% accuracy, concerning


class ApprovalConflictType(Enum):
    """Types of approval conflicts."""
    DIRECT_CONTRADICTION = "direct_contradiction"      # A says good, B says bad
    SEVERITY_MISMATCH = "severity_mismatch"            # Different severity ratings
    CITATION_DISAGREEMENT = "citation_disagreement"    # Disagreement on citations
    HALLUCINATION_MISS = "hallucination_miss"          # One missed hallucination
    CONTEXT_INTERPRETATION = "context_interpretation"  # Different understanding


class ReviewerFatigueLevel(Enum):
    """Reviewer fatigue classification."""
    FRESH = "fresh"           # First 2 hours of session
    NORMAL = "normal"         # 2-4 hours into session
    FATIGUED = "fatigued"     # 4-6 hours, performance declining
    EXHAUSTED = "exhausted"   # >6 hours, performance significantly impacted


@dataclass
class ReviewerSession:
    """Single reviewer work session."""
    session_id: str
    reviewer_id: str
    start_time: str
    end_time: Optional[str]
    chunks_reviewed: int
    issues_found: int
    accuracy: float          # 0-1
    avg_review_time: float   # seconds per review
    fatigue_level: str
    trust_score: float       # 0-1
    notes: str = ""
    
    def to_dict(self):
        return asdict(self)


@dataclass
class ApprovalConflict:
    """Conflict between reviewers on same chunk."""
    conflict_id: str
    chunk_id: int
    reviewer_a: str
    reviewer_b: str
    a_decision: str          # "accept"/"reject"/"flag"
    b_decision: str
    conflict_type: str
    severity: str            # "low"/"medium"/"high"
    resolution: Optional[str] = None
    resolved_by: Optional[str] = None
    resolution_time: Optional[float] = None  # minutes


@dataclass
class ReviewerFatigueMetrics:
    """Fatigue indicators for a reviewer."""
    reviewer_id: str
    session_id: str
    session_hour: int
    chunks_reviewed_this_hour: int
    issues_found_this_hour: int
    accuracy_this_hour: float
    avg_review_time_this_hour: float
    error_patterns: Dict[str, int] = field(default_factory=dict)
    fatigue_level: str = ReviewerFatigueLevel.FRESH.value
    degradation_rate: float = 0.0  # % per hour


@dataclass
class ReviewerTrustScore:
    """Comprehensive trust assessment for reviewer."""
    reviewer_id: str
    timestamp: str
    accuracy_30day: float      # Last 30 days accuracy
    consistency: float         # Consistency with other reviewers
    conflict_rate: float       # % of reviews with conflicts
    conflict_resolution_rate: float  # % resolved favorably
    experience_level: float    # Based on reviews completed
    fatigue_resistance: float  # Maintains performance under fatigue
    overall_trust_score: float # Weighted combination
    trust_level: str          # EXPERT/TRUSTED/STANDARD/DEVELOPING/AT_RISK


class ReviewerSessionTracker:
    """Track real reviewer sessions with detailed analytics."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviewer_sessions (
                session_id TEXT PRIMARY KEY,
                reviewer_id TEXT,
                start_time TEXT,
                end_time TEXT,
                chunks_reviewed INT,
                issues_found INT,
                accuracy REAL,
                avg_review_time REAL,
                fatigue_level TEXT,
                trust_score REAL,
                notes TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_session(self, session: ReviewerSession) -> ReviewerSession:
        """Record a reviewer session."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT OR REPLACE INTO reviewer_sessions 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            session.session_id,
            session.reviewer_id,
            session.start_time,
            session.end_time,
            session.chunks_reviewed,
            session.issues_found,
            session.accuracy,
            session.avg_review_time,
            session.fatigue_level,
            session.trust_score,
            session.notes,
            now
        ))
        
        conn.commit()
        conn.close()
        return session
    
    def get_session(self, session_id: str) -> Optional[ReviewerSession]:
        """Retrieve a session."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('SELECT * FROM reviewer_sessions WHERE session_id = ?', (session_id,))
        row = c.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return ReviewerSession(
            session_id=row[0],
            reviewer_id=row[1],
            start_time=row[2],
            end_time=row[3],
            chunks_reviewed=row[4],
            issues_found=row[5],
            accuracy=row[6],
            avg_review_time=row[7],
            fatigue_level=row[8],
            trust_score=row[9],
            notes=row[10]
        )
    
    def get_reviewer_sessions(self, reviewer_id: str, days: int = 7) -> List[ReviewerSession]:
        """Get all sessions for a reviewer in last N days."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        c.execute('''
            SELECT * FROM reviewer_sessions 
            WHERE reviewer_id = ? AND start_time >= ?
            ORDER BY start_time DESC
        ''', (reviewer_id, cutoff))
        
        rows = c.fetchall()
        conn.close()
        
        return [
            ReviewerSession(
                session_id=row[0],
                reviewer_id=row[1],
                start_time=row[2],
                end_time=row[3],
                chunks_reviewed=row[4],
                issues_found=row[5],
                accuracy=row[6],
                avg_review_time=row[7],
                fatigue_level=row[8],
                trust_score=row[9],
                notes=row[10]
            )
            for row in rows
        ]


class ApprovalConflictDetector:
    """Detect and track conflicts between reviewers."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS approval_conflicts (
                conflict_id TEXT PRIMARY KEY,
                chunk_id INT,
                reviewer_a TEXT,
                reviewer_b TEXT,
                a_decision TEXT,
                b_decision TEXT,
                conflict_type TEXT,
                severity TEXT,
                resolution TEXT,
                resolved_by TEXT,
                resolution_time REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_conflict(self, conflict: ApprovalConflict) -> ApprovalConflict:
        """Record a conflict between reviewers."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT OR REPLACE INTO approval_conflicts
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            conflict.conflict_id,
            conflict.chunk_id,
            conflict.reviewer_a,
            conflict.reviewer_b,
            conflict.a_decision,
            conflict.b_decision,
            conflict.conflict_type,
            conflict.severity,
            conflict.resolution,
            conflict.resolved_by,
            conflict.resolution_time,
            now
        ))
        
        conn.commit()
        conn.close()
        return conflict
    
    def detect_conflict(
        self,
        chunk_id: int,
        reviewer_a: str,
        decision_a: str,
        reviewer_b: str,
        decision_b: str
    ) -> Optional[ApprovalConflict]:
        """Detect if two decisions conflict."""
        if decision_a == decision_b:
            return None  # No conflict
        
        # Determine conflict type
        if decision_a in ["accept", "reject"] and decision_b in ["accept", "reject"]:
            conflict_type = ApprovalConflictType.DIRECT_CONTRADICTION.value
            severity = "high"
        else:
            conflict_type = ApprovalConflictType.SEVERITY_MISMATCH.value
            severity = "medium"
        
        conflict = ApprovalConflict(
            conflict_id=f"conf_{chunk_id}_{reviewer_a}_{reviewer_b}",
            chunk_id=chunk_id,
            reviewer_a=reviewer_a,
            reviewer_b=reviewer_b,
            a_decision=decision_a,
            b_decision=decision_b,
            conflict_type=conflict_type,
            severity=severity
        )
        
        return self.record_conflict(conflict)
    
    def get_conflict_rate(self, reviewer_id: str, days: int = 30) -> float:
        """Get conflict rate for a reviewer."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        # Total reviews
        c.execute('''
            SELECT COUNT(*) FROM reviewer_sessions 
            WHERE reviewer_id = ? AND start_time >= ?
        ''', (reviewer_id, cutoff))
        total_reviews = c.fetchone()[0]
        
        # Conflicts involving this reviewer
        c.execute('''
            SELECT COUNT(*) FROM approval_conflicts
            WHERE (reviewer_a = ? OR reviewer_b = ?) 
            AND created_at >= ?
        ''', (reviewer_id, reviewer_id, cutoff))
        conflicts = c.fetchone()[0]
        
        conn.close()
        
        if total_reviews == 0:
            return 0.0
        
        return conflicts / total_reviews


class ReviewerFatigueAnalyzer:
    """Track reviewer fatigue and performance degradation."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviewer_fatigue_metrics (
                metric_id TEXT PRIMARY KEY,
                reviewer_id TEXT,
                session_id TEXT,
                session_hour INT,
                chunks_reviewed_this_hour INT,
                issues_found_this_hour INT,
                accuracy_this_hour REAL,
                avg_review_time_this_hour REAL,
                error_patterns TEXT,
                fatigue_level TEXT,
                degradation_rate REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_fatigue_metrics(self, metrics: ReviewerFatigueMetrics) -> ReviewerFatigueMetrics:
        """Record fatigue metrics for a reviewer hour."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        metric_id = f"fatigue_{metrics.reviewer_id}_{metrics.session_id}_{metrics.session_hour}"
        
        c.execute('''
            INSERT OR REPLACE INTO reviewer_fatigue_metrics
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metric_id,
            metrics.reviewer_id,
            metrics.session_id,
            metrics.session_hour,
            metrics.chunks_reviewed_this_hour,
            metrics.issues_found_this_hour,
            metrics.accuracy_this_hour,
            metrics.avg_review_time_this_hour,
            json.dumps(metrics.error_patterns),
            metrics.fatigue_level,
            metrics.degradation_rate,
            now
        ))
        
        conn.commit()
        conn.close()
        return metrics
    
    def detect_fatigue_level(self, accuracy_by_hour: Dict[int, float]) -> ReviewerFatigueLevel:
        """Detect fatigue level based on performance degradation."""
        if not accuracy_by_hour:
            return ReviewerFatigueLevel.FRESH
        
        hours = sorted(accuracy_by_hour.keys())
        session_hour = max(hours) if hours else 0
        
        if session_hour < 2:
            return ReviewerFatigueLevel.FRESH
        elif session_hour < 4:
            return ReviewerFatigueLevel.NORMAL
        elif session_hour < 6:
            return ReviewerFatigueLevel.FATIGUED
        else:
            return ReviewerFatigueLevel.EXHAUSTED
    
    def calculate_degradation_rate(self, accuracy_by_hour: Dict[int, float]) -> float:
        """Calculate performance degradation per hour."""
        if len(accuracy_by_hour) < 2:
            return 0.0
        
        accuracies = [accuracy_by_hour[h] for h in sorted(accuracy_by_hour.keys())]
        
        if accuracies[0] == 0:
            return 0.0
        
        # Linear degradation rate
        total_change = accuracies[-1] - accuracies[0]
        hours_elapsed = len(accuracies) - 1
        
        if hours_elapsed == 0:
            return 0.0
        
        return total_change / hours_elapsed


class ReviewerTrustScorer:
    """Score reviewer trust based on multiple factors."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviewer_trust_scores (
                score_id TEXT PRIMARY KEY,
                reviewer_id TEXT,
                timestamp TEXT,
                accuracy_30day REAL,
                consistency REAL,
                conflict_rate REAL,
                conflict_resolution_rate REAL,
                experience_level REAL,
                fatigue_resistance REAL,
                overall_trust_score REAL,
                trust_level TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def calculate_trust_score(
        self,
        reviewer_id: str,
        accuracy_30day: float,
        consistency: float,
        conflict_rate: float,
        conflict_resolution_rate: float,
        experience_level: float,
        fatigue_resistance: float
    ) -> ReviewerTrustScore:
        """Calculate comprehensive trust score."""
        
        # Weighted formula
        trust_score = (
            accuracy_30day * 0.35 +           # Most important
            consistency * 0.25 +              # Important
            (1 - conflict_rate) * 0.15 +      # Moderate
            conflict_resolution_rate * 0.10 + # Less important
            experience_level * 0.10 +         # Experience matters
            fatigue_resistance * 0.05         # Nice to have
        )
        
        # Determine trust level
        if trust_score >= 0.95:
            trust_level = ReviewerTrustLevel.EXPERT.value
        elif trust_score >= 0.90:
            trust_level = ReviewerTrustLevel.TRUSTED.value
        elif trust_score >= 0.80:
            trust_level = ReviewerTrustLevel.STANDARD.value
        elif trust_score >= 0.70:
            trust_level = ReviewerTrustLevel.DEVELOPING.value
        else:
            trust_level = ReviewerTrustLevel.AT_RISK.value
        
        score = ReviewerTrustScore(
            reviewer_id=reviewer_id,
            timestamp=datetime.now().isoformat(),
            accuracy_30day=accuracy_30day,
            consistency=consistency,
            conflict_rate=conflict_rate,
            conflict_resolution_rate=conflict_resolution_rate,
            experience_level=experience_level,
            fatigue_resistance=fatigue_resistance,
            overall_trust_score=trust_score,
            trust_level=trust_level
        )
        
        return self._store_trust_score(score)
    
    def _store_trust_score(self, score: ReviewerTrustScore) -> ReviewerTrustScore:
        """Store trust score in database."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        score_id = f"trust_{score.reviewer_id}_{int(datetime.now().timestamp())}"
        now = datetime.now().isoformat()
        
        c.execute('''
            INSERT INTO reviewer_trust_scores
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            score_id,
            score.reviewer_id,
            score.timestamp,
            score.accuracy_30day,
            score.consistency,
            score.conflict_rate,
            score.conflict_resolution_rate,
            score.experience_level,
            score.fatigue_resistance,
            score.overall_trust_score,
            score.trust_level,
            now
        ))
        
        conn.commit()
        conn.close()
        return score
    
    def get_trust_score(self, reviewer_id: str) -> Optional[ReviewerTrustScore]:
        """Get latest trust score for reviewer."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT * FROM reviewer_trust_scores 
            WHERE reviewer_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        ''', (reviewer_id,))
        
        row = c.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return ReviewerTrustScore(
            reviewer_id=row[1],
            timestamp=row[2],
            accuracy_30day=row[3],
            consistency=row[4],
            conflict_rate=row[5],
            conflict_resolution_rate=row[6],
            experience_level=row[7],
            fatigue_resistance=row[8],
            overall_trust_score=row[9],
            trust_level=row[10]
        )


class PilotUserWorkflowEngine:
    """Master orchestrator for pilot user workflows."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.session_tracker = ReviewerSessionTracker(db_path)
        self.conflict_detector = ApprovalConflictDetector(db_path)
        self.fatigue_analyzer = ReviewerFatigueAnalyzer(db_path)
        self.trust_scorer = ReviewerTrustScorer(db_path)
    
    def generate_workflow_summary(self, hours: int = 24) -> Dict:
        """Generate comprehensive workflow summary."""
        return {
            "period_hours": hours,
            "summary": "Pilot workflow analytics available through component trackers",
            "components": [
                "session_tracker",
                "conflict_detector",
                "fatigue_analyzer",
                "trust_scorer"
            ]
        }


if __name__ == "__main__":
    # Example usage
    db_path = "output/index.db"
    
    engine = PilotUserWorkflowEngine(db_path)
    summary = engine.generate_workflow_summary(24)
    print(json.dumps(summary, indent=2))
