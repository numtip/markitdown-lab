"""
RAE Pilot Deployment - Limited-user operation, curated datasets, operational logging, feedback collection.

Enables:
- Limited user operation (test with subset of real users)
- Curated dataset selection (specific document types/sources)
- Operational logging for pilot feedback
- Feedback collection and aggregation
"""

import sqlite3
import json
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class PilotPhaseType(Enum):
    """Stages of pilot deployment."""
    ALPHA = "alpha"                 # Internal testing
    BETA = "beta"                   # Limited external users
    GAMMA = "gamma"                 # Wider pilot
    PRODUCTION = "production"       # Full deployment


class UserCohortType(Enum):
    """Types of user cohorts."""
    INTERNAL = "internal"           # Internal team
    POWER_USERS = "power_users"     # Expert external users
    GENERAL_USERS = "general"       # General user population
    CONTROL = "control"             # Control group (no pilot)


class DatasetCurationStrategy(Enum):
    """Strategies for dataset curation."""
    RANDOM_SAMPLE = "random"        # Random sample
    REPRESENTATIVE = "representative"  # Representative distribution
    CURATED = "curated"             # Manually curated
    GROWTH = "growth"               # Growing dataset over time


class PilotFeedbackType(Enum):
    """Types of feedback from pilot."""
    ISSUE = "issue"                 # Problem found
    SUGGESTION = "suggestion"       # Improvement idea
    PAIN_POINT = "pain_point"       # Operational difficulty
    SUCCESS = "success"             # What's working well


@dataclass
class PilotUserProfile:
    """Profile of pilot user."""
    user_id: str
    cohort_type: str
    expertise_level: str            # "novice" / "intermediate" / "expert"
    expected_queries_per_day: int
    primary_use_case: str
    start_date: str
    data_access_level: str          # "limited" / "standard" / "full"
    feedback_frequency: str         # How often to solicit feedback


@dataclass
class CuratedDataset:
    """Curated dataset for pilot."""
    dataset_id: str
    name: str
    curation_strategy: str
    total_documents: int
    total_chunks: int
    document_types: List[str]       # ["pdf", "thai_text", "archived"]
    source_categories: List[str]    # Document sources
    quality_threshold: float        # Minimum quality (0-1)
    coverage_pct: float            # % of document collection


@dataclass
class PilotOperationLog:
    """Log entry for pilot operations."""
    log_id: str
    timestamp: str
    user_id: Optional[str]
    action_type: str                # "query", "review", "escalation", "error"
    details: Dict = field(default_factory=dict)
    success: bool = True
    error_message: Optional[str] = None
    latency_ms: Optional[float] = None


@dataclass
class PilotUserFeedback:
    """Feedback from pilot user."""
    feedback_id: str
    user_id: str
    timestamp: str
    feedback_type: str              # ISSUE to SUCCESS
    content: str                    # Feedback text
    severity: Optional[str] = None  # For issues: low/medium/high
    attachments: List[str] = field(default_factory=list)  # Related chunk IDs
    action_taken: Optional[str] = None
    resolution_status: Optional[str] = None


@dataclass
class PilotPhaseMetrics:
    """Metrics for pilot phase."""
    phase: str
    start_date: str
    end_date: Optional[str]
    active_users: int
    total_queries: int
    avg_latency_ms: float
    error_rate: float
    user_satisfaction: float        # 1-5 scale
    issues_found: int
    critical_blockers: int


class PilotUserManager:
    """Manage pilot user profiles and cohorts."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS pilot_users (
                user_id TEXT PRIMARY KEY,
                cohort_type TEXT,
                expertise_level TEXT,
                expected_queries_per_day INT,
                primary_use_case TEXT,
                start_date TEXT,
                data_access_level TEXT,
                feedback_frequency TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def register_pilot_user(self, profile: PilotUserProfile) -> PilotUserProfile:
        """Register user for pilot."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT OR REPLACE INTO pilot_users
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            profile.user_id,
            profile.cohort_type,
            profile.expertise_level,
            profile.expected_queries_per_day,
            profile.primary_use_case,
            profile.start_date,
            profile.data_access_level,
            profile.feedback_frequency,
            now
        ))
        
        conn.commit()
        conn.close()
        return profile
    
    def get_pilot_cohort(self, cohort_type: str) -> List[PilotUserProfile]:
        """Get all users in a cohort."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT * FROM pilot_users WHERE cohort_type = ?
        ''', (cohort_type,))
        
        rows = c.fetchall()
        conn.close()
        
        profiles = []
        for row in rows:
            profile = PilotUserProfile(
                user_id=row[0],
                cohort_type=row[1],
                expertise_level=row[2],
                expected_queries_per_day=row[3],
                primary_use_case=row[4],
                start_date=row[5],
                data_access_level=row[6],
                feedback_frequency=row[7]
            )
            profiles.append(profile)
        
        return profiles
    
    def get_cohort_summary(self) -> Dict[str, int]:
        """Get user count by cohort."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT cohort_type, COUNT(*) FROM pilot_users
            GROUP BY cohort_type
        ''')
        
        summary = dict(c.fetchall())
        conn.close()
        return summary


class DatasetCurator:
    """Manage curated datasets for pilot."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS curated_datasets (
                dataset_id TEXT PRIMARY KEY,
                name TEXT,
                curation_strategy TEXT,
                total_documents INT,
                total_chunks INT,
                document_types TEXT,
                source_categories TEXT,
                quality_threshold REAL,
                coverage_pct REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_dataset(self, dataset: CuratedDataset) -> CuratedDataset:
        """Create curated dataset."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT INTO curated_datasets
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            dataset.dataset_id,
            dataset.name,
            dataset.curation_strategy,
            dataset.total_documents,
            dataset.total_chunks,
            json.dumps(dataset.document_types),
            json.dumps(dataset.source_categories),
            dataset.quality_threshold,
            dataset.coverage_pct,
            now
        ))
        
        conn.commit()
        conn.close()
        return dataset
    
    def get_dataset(self, dataset_id: str) -> Optional[CuratedDataset]:
        """Get dataset details."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT * FROM curated_datasets WHERE dataset_id = ?
        ''', (dataset_id,))
        
        row = c.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return CuratedDataset(
            dataset_id=row[0],
            name=row[1],
            curation_strategy=row[2],
            total_documents=row[3],
            total_chunks=row[4],
            document_types=json.loads(row[5]),
            source_categories=json.loads(row[6]),
            quality_threshold=row[7],
            coverage_pct=row[8]
        )


class PilotOperationLogger:
    """Log all pilot operations."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS pilot_operation_logs (
                log_id TEXT PRIMARY KEY,
                timestamp TEXT,
                user_id TEXT,
                action_type TEXT,
                details TEXT,
                success INT,
                error_message TEXT,
                latency_ms REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def log_operation(self, log: PilotOperationLog) -> PilotOperationLog:
        """Log pilot operation."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        log_id = f"log_{int(datetime.now().timestamp() * 1000)}"
        
        c.execute('''
            INSERT INTO pilot_operation_logs
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            log_id,
            log.timestamp,
            log.user_id,
            log.action_type,
            json.dumps(log.details),
            1 if log.success else 0,
            log.error_message,
            log.latency_ms,
            now
        ))
        
        conn.commit()
        conn.close()
        return log
    
    def get_operation_logs(
        self,
        user_id: Optional[str] = None,
        action_type: Optional[str] = None,
        hours: int = 24
    ) -> List[PilotOperationLog]:
        """Retrieve operation logs."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        query = 'SELECT * FROM pilot_operation_logs WHERE created_at >= ?'
        params = [cutoff]
        
        if user_id:
            query += ' AND user_id = ?'
            params.append(user_id)
        
        if action_type:
            query += ' AND action_type = ?'
            params.append(action_type)
        
        query += ' ORDER BY created_at DESC'
        
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        
        logs = []
        for row in rows:
            log = PilotOperationLog(
                log_id=row[0],
                timestamp=row[1],
                user_id=row[2],
                action_type=row[3],
                details=json.loads(row[4]) if row[4] else {},
                success=bool(row[5]),
                error_message=row[6],
                latency_ms=row[7]
            )
            logs.append(log)
        
        return logs


class PilotFeedbackCollector:
    """Collect and analyze pilot feedback."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS pilot_feedback (
                feedback_id TEXT PRIMARY KEY,
                user_id TEXT,
                timestamp TEXT,
                feedback_type TEXT,
                content TEXT,
                severity TEXT,
                attachments TEXT,
                action_taken TEXT,
                resolution_status TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_feedback(self, feedback: PilotUserFeedback) -> PilotUserFeedback:
        """Record user feedback."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT INTO pilot_feedback
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            feedback.feedback_id,
            feedback.user_id,
            feedback.timestamp,
            feedback.feedback_type,
            feedback.content,
            feedback.severity,
            json.dumps(feedback.attachments),
            feedback.action_taken,
            feedback.resolution_status,
            now
        ))
        
        conn.commit()
        conn.close()
        return feedback
    
    def get_feedback_summary(self, hours: int = 24) -> Dict:
        """Get feedback summary."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        # Total feedback by type
        c.execute('''
            SELECT feedback_type, COUNT(*) FROM pilot_feedback
            WHERE created_at >= ?
            GROUP BY feedback_type
        ''', (cutoff,))
        
        by_type = dict(c.fetchall())
        
        # Issues by severity
        c.execute('''
            SELECT severity, COUNT(*) FROM pilot_feedback
            WHERE feedback_type = 'issue' AND created_at >= ?
            GROUP BY severity
        ''', (cutoff,))
        
        issues_by_severity = dict(c.fetchall())
        
        # Unresolved issues
        c.execute('''
            SELECT COUNT(*) FROM pilot_feedback
            WHERE feedback_type = 'issue' 
            AND resolution_status IS NULL 
            AND created_at >= ?
        ''', (cutoff,))
        
        unresolved = c.fetchone()[0]
        
        conn.close()
        
        return {
            "period_hours": hours,
            "total_feedback": sum(by_type.values()),
            "by_type": by_type,
            "issues_by_severity": issues_by_severity,
            "unresolved_issues": unresolved
        }


class PilotPhaseTracker:
    """Track metrics for pilot phases."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS pilot_phase_metrics (
                metric_id TEXT PRIMARY KEY,
                phase TEXT,
                start_date TEXT,
                end_date TEXT,
                active_users INT,
                total_queries INT,
                avg_latency_ms REAL,
                error_rate REAL,
                user_satisfaction REAL,
                issues_found INT,
                critical_blockers INT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_phase_metrics(self, metrics: PilotPhaseMetrics) -> PilotPhaseMetrics:
        """Record phase metrics."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        metric_id = f"phase_{metrics.phase}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO pilot_phase_metrics
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metric_id,
            metrics.phase,
            metrics.start_date,
            metrics.end_date,
            metrics.active_users,
            metrics.total_queries,
            metrics.avg_latency_ms,
            metrics.error_rate,
            metrics.user_satisfaction,
            metrics.issues_found,
            metrics.critical_blockers,
            now
        ))
        
        conn.commit()
        conn.close()
        return metrics


class RAEPilotDeploymentEngine:
    """Master orchestrator for RAE pilot deployment."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.user_manager = PilotUserManager(db_path)
        self.curator = DatasetCurator(db_path)
        self.logger = PilotOperationLogger(db_path)
        self.feedback = PilotFeedbackCollector(db_path)
        self.phase_tracker = PilotPhaseTracker(db_path)
    
    def generate_deployment_summary(self) -> Dict:
        """Generate pilot deployment summary."""
        cohort_summary = self.user_manager.get_cohort_summary()
        feedback_summary = self.feedback.get_feedback_summary(hours=24)
        
        return {
            "deployment_status": "active",
            "cohorts": cohort_summary,
            "feedback_24h": feedback_summary,
            "components": [
                "user_management",
                "dataset_curation",
                "operation_logging",
                "feedback_collection",
                "phase_tracking"
            ]
        }


if __name__ == "__main__":
    # Example usage
    db_path = "output/index.db"
    
    engine = RAEPilotDeploymentEngine(db_path)
    summary = engine.generate_deployment_summary()
    print(json.dumps(summary, indent=2, default=str))
