"""
Operational Governance - Approval escalation, audit trails, reviewer accountability, sensitive-data workflows.

Provides:
- Approval escalation policies based on content type, issues, conflicts
- Complete audit trails for compliance
- Reviewer accountability tracking
- Sensitive data handling workflows
"""

import sqlite3
import json
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class ApprovalEscalationType(Enum):
    """Types of escalation needed."""
    NONE = "none"                      # No escalation needed
    REVIEWER_CONFLICT = "conflict"     # Reviewers disagree
    SENSITIVITY = "sensitivity"        # Sensitive content detected
    QUALITY_CONCERN = "quality"        # Quality issues present
    AUDIT_REQUIRED = "audit"           # Audit/compliance review needed
    SECURITY = "security"              # Security/credential issue


class AuditEventType(Enum):
    """Types of audit events."""
    CONTENT_REVIEWED = "reviewed"
    ISSUE_FLAGGED = "flagged"
    ESCALATION = "escalation"
    RESOLUTION = "resolution"
    OVERRIDE = "override"
    ACCESS = "access"


class ReviewerAccountabilityLevel(Enum):
    """Reviewer accountability classification."""
    AUTONOMOUS = "autonomous"          # Can approve independently
    PAIRED = "paired"                  # Needs 2nd opinion
    SUPERVISED = "supervised"          # Needs supervisor approval
    AUDIT_ONLY = "audit_only"         # For audit/compliance only


@dataclass
class ApprovalEscalationPolicy:
    """Policy for when to escalate approvals."""
    policy_id: str
    trigger_type: str               # Type of escalation trigger
    trigger_threshold: int          # When to trigger (count or %)
    escalation_level: str           # Level to escalate to
    required_approvals: int         # How many approvals needed
    timeout_minutes: int            # How long before auto-escalate


@dataclass
class AuditTrailEntry:
    """Single entry in audit trail."""
    event_id: str
    timestamp: str
    actor_id: str                   # Who performed action
    action_type: str                # Type of action
    target_id: str                  # What was affected (chunk_id, etc)
    details: Dict = field(default_factory=dict)  # Action details
    ip_address: Optional[str] = None
    session_id: Optional[str] = None


@dataclass
class ReviewerAccountability:
    """Accountability metrics for reviewer."""
    reviewer_id: str
    period_start: str
    period_end: str
    reviews_completed: int
    issues_flagged: int
    escalations_triggered: int
    overrides_requested: int
    override_approval_rate: float   # % of override requests approved
    audit_level: str                # AUTONOMOUS to AUDIT_ONLY
    accountability_score: float     # 0-100


@dataclass
class SensitiveDataWorkflow:
    """Workflow for handling sensitive data."""
    workflow_id: str
    content_id: int                 # Content with sensitive data
    sensitivity_level: str          # LOW / MEDIUM / HIGH / CRITICAL
    sensitive_elements: List[str]   # What was sensitive
    access_restrictions: List[str]  # Who can see this
    handling_procedure: str         # How to handle
    status: str                     # pending / approved / rejected / quarantined
    approver_id: Optional[str] = None
    approval_timestamp: Optional[str] = None


class ApprovalEscalationEngine:
    """Manage approval escalation policies and execution."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS approval_policies (
                policy_id TEXT PRIMARY KEY,
                trigger_type TEXT,
                trigger_threshold INT,
                escalation_level TEXT,
                required_approvals INT,
                timeout_minutes INT,
                created_at TEXT
            )
        ''')
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS escalations (
                escalation_id TEXT PRIMARY KEY,
                content_id INT,
                escalation_type TEXT,
                requested_by TEXT,
                status TEXT,
                approvals_received INT,
                required_approvals INT,
                created_at TEXT,
                resolved_at TEXT,
                resolver_id TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_policy(self, policy: ApprovalEscalationPolicy) -> ApprovalEscalationPolicy:
        """Create escalation policy."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT OR REPLACE INTO approval_policies
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            policy.policy_id,
            policy.trigger_type,
            policy.trigger_threshold,
            policy.escalation_level,
            policy.required_approvals,
            policy.timeout_minutes,
            now
        ))
        
        conn.commit()
        conn.close()
        return policy
    
    def trigger_escalation(
        self,
        content_id: int,
        escalation_type: str,
        requested_by: str,
        required_approvals: int
    ) -> str:
        """Trigger content escalation."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        escalation_id = f"esc_{content_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO escalations
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            escalation_id,
            content_id,
            escalation_type,
            requested_by,
            "pending",
            0,
            required_approvals,
            now,
            None,
            None
        ))
        
        conn.commit()
        conn.close()
        return escalation_id
    
    def record_escalation_approval(
        self,
        escalation_id: str,
        approver_id: str
    ) -> bool:
        """Record approval for escalation."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get current approval count
        c.execute('''
            SELECT approvals_received, required_approvals FROM escalations
            WHERE escalation_id = ?
        ''', (escalation_id,))
        
        row = c.fetchone()
        if not row:
            conn.close()
            return False
        
        current_approvals, required_approvals = row
        new_count = current_approvals + 1
        
        # Update approval count
        c.execute('''
            UPDATE escalations 
            SET approvals_received = ?
            WHERE escalation_id = ?
        ''', (new_count, escalation_id))
        
        # If threshold reached, mark as resolved
        if new_count >= required_approvals:
            now = datetime.now().isoformat()
            c.execute('''
                UPDATE escalations
                SET status = ?, resolved_at = ?, resolver_id = ?
                WHERE escalation_id = ?
            ''', ("approved", now, approver_id, escalation_id))
        
        conn.commit()
        conn.close()
        return True


class AuditTrailRecorder:
    """Record and retrieve audit trail events."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS audit_trail (
                event_id TEXT PRIMARY KEY,
                timestamp TEXT,
                actor_id TEXT,
                action_type TEXT,
                target_id TEXT,
                details TEXT,
                ip_address TEXT,
                session_id TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_event(self, entry: AuditTrailEntry) -> AuditTrailEntry:
        """Record audit trail event."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT INTO audit_trail
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            entry.event_id,
            entry.timestamp,
            entry.actor_id,
            entry.action_type,
            entry.target_id,
            json.dumps(entry.details),
            entry.ip_address,
            entry.session_id,
            now
        ))
        
        conn.commit()
        conn.close()
        return entry
    
    def get_audit_trail(
        self,
        target_id: Optional[str] = None,
        actor_id: Optional[str] = None,
        action_type: Optional[str] = None,
        hours: int = 24
    ) -> List[AuditTrailEntry]:
        """Retrieve audit trail entries."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        query = 'SELECT * FROM audit_trail WHERE created_at >= ?'
        params = [cutoff]
        
        if target_id:
            query += ' AND target_id = ?'
            params.append(target_id)
        
        if actor_id:
            query += ' AND actor_id = ?'
            params.append(actor_id)
        
        if action_type:
            query += ' AND action_type = ?'
            params.append(action_type)
        
        query += ' ORDER BY created_at DESC'
        
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()
        
        entries = []
        for row in rows:
            entry = AuditTrailEntry(
                event_id=row[0],
                timestamp=row[1],
                actor_id=row[2],
                action_type=row[3],
                target_id=row[4],
                details=json.loads(row[5]) if row[5] else {},
                ip_address=row[6],
                session_id=row[7]
            )
            entries.append(entry)
        
        return entries
    
    def get_compliance_report(self, days: int = 30) -> Dict:
        """Generate compliance report from audit trail."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        # Summary statistics
        c.execute('''
            SELECT action_type, COUNT(*) 
            FROM audit_trail 
            WHERE created_at >= ?
            GROUP BY action_type
        ''', (cutoff,))
        
        action_counts = dict(c.fetchall())
        
        # Actor activity
        c.execute('''
            SELECT actor_id, COUNT(*) 
            FROM audit_trail 
            WHERE created_at >= ?
            GROUP BY actor_id
            ORDER BY COUNT(*) DESC
        ''', (cutoff,))
        
        actor_activity = dict(c.fetchall())
        
        conn.close()
        
        return {
            "period_days": days,
            "total_events": sum(action_counts.values()),
            "by_action": action_counts,
            "by_actor": actor_activity
        }


class ReviewerAccountabilityTracker:
    """Track reviewer accountability metrics."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS reviewer_accountability (
                accountability_id TEXT PRIMARY KEY,
                reviewer_id TEXT,
                period_start TEXT,
                period_end TEXT,
                reviews_completed INT,
                issues_flagged INT,
                escalations_triggered INT,
                overrides_requested INT,
                override_approval_rate REAL,
                audit_level TEXT,
                accountability_score REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_accountability(
        self,
        accountability: ReviewerAccountability
    ) -> ReviewerAccountability:
        """Record accountability metrics."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        accountability_id = f"acct_{accountability.reviewer_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO reviewer_accountability
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            accountability_id,
            accountability.reviewer_id,
            accountability.period_start,
            accountability.period_end,
            accountability.reviews_completed,
            accountability.issues_flagged,
            accountability.escalations_triggered,
            accountability.overrides_requested,
            accountability.override_approval_rate,
            accountability.audit_level,
            accountability.accountability_score,
            now
        ))
        
        conn.commit()
        conn.close()
        return accountability
    
    def calculate_accountability_score(
        self,
        issues_flagged: int,
        reviews_completed: int,
        escalations_triggered: int,
        overrides_requested: int,
        overrides_approved: int
    ) -> float:
        """Calculate accountability score."""
        if reviews_completed == 0:
            return 0.0
        
        # Issue detection rate (higher = better)
        issue_rate = min(issues_flagged / reviews_completed, 1.0)
        
        # Escalation frequency (lower is better)
        escalation_freq = escalations_triggered / reviews_completed
        escalation_score = max(0.0, 1.0 - escalation_freq)
        
        # Override approval rate (higher = more trusted)
        override_rate = (
            overrides_approved / overrides_requested 
            if overrides_requested > 0 else 0.5
        )
        
        # Weighted score
        score = (
            issue_rate * 0.40 +
            escalation_score * 0.35 +
            override_rate * 0.25
        ) * 100
        
        return min(score, 100.0)
    
    def determine_audit_level(
        self,
        accountability_score: float,
        conflict_rate: float,
        escalation_rate: float
    ) -> str:
        """Determine audit level based on metrics."""
        
        if accountability_score >= 90 and conflict_rate < 0.05 and escalation_rate < 0.05:
            return ReviewerAccountabilityLevel.AUTONOMOUS.value
        elif accountability_score >= 75 and conflict_rate < 0.15 and escalation_rate < 0.10:
            return ReviewerAccountabilityLevel.PAIRED.value
        elif accountability_score >= 50:
            return ReviewerAccountabilityLevel.SUPERVISED.value
        else:
            return ReviewerAccountabilityLevel.AUDIT_ONLY.value


class SensitiveDataWorkflowManager:
    """Manage sensitive data handling workflows."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS sensitive_data_workflows (
                workflow_id TEXT PRIMARY KEY,
                content_id INT,
                sensitivity_level TEXT,
                sensitive_elements TEXT,
                access_restrictions TEXT,
                handling_procedure TEXT,
                status TEXT,
                approver_id TEXT,
                approval_timestamp TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_workflow(
        self,
        content_id: int,
        sensitivity_level: str,
        sensitive_elements: List[str],
        access_restrictions: List[str],
        handling_procedure: str
    ) -> SensitiveDataWorkflow:
        """Create sensitive data workflow."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        workflow_id = f"sdw_{content_id}_{int(datetime.now().timestamp())}"
        
        workflow = SensitiveDataWorkflow(
            workflow_id=workflow_id,
            content_id=content_id,
            sensitivity_level=sensitivity_level,
            sensitive_elements=sensitive_elements,
            access_restrictions=access_restrictions,
            handling_procedure=handling_procedure,
            status="pending"
        )
        
        c.execute('''
            INSERT INTO sensitive_data_workflows
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            workflow_id,
            content_id,
            sensitivity_level,
            json.dumps(sensitive_elements),
            json.dumps(access_restrictions),
            handling_procedure,
            "pending",
            None,
            None,
            now
        ))
        
        conn.commit()
        conn.close()
        return workflow
    
    def approve_workflow(
        self,
        workflow_id: str,
        approver_id: str,
        status: str = "approved"
    ) -> bool:
        """Approve or reject sensitive data workflow."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            UPDATE sensitive_data_workflows
            SET status = ?, approver_id = ?, approval_timestamp = ?
            WHERE workflow_id = ?
        ''', (status, approver_id, now, workflow_id))
        
        affected = c.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0


class OperationalGovernanceEngine:
    """Master orchestrator for operational governance."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.escalation = ApprovalEscalationEngine(db_path)
        self.audit = AuditTrailRecorder(db_path)
        self.accountability = ReviewerAccountabilityTracker(db_path)
        self.sensitive_data = SensitiveDataWorkflowManager(db_path)
    
    def generate_governance_summary(self, hours: int = 24) -> Dict:
        """Generate governance operations summary."""
        return {
            "period_hours": hours,
            "components": [
                "escalation_engine",
                "audit_trail",
                "accountability_tracking",
                "sensitive_data_workflows"
            ],
            "compliance_ready": True
        }


if __name__ == "__main__":
    # Example usage
    db_path = "output/index.db"
    
    engine = OperationalGovernanceEngine(db_path)
    summary = engine.generate_governance_summary(24)
    print(json.dumps(summary, indent=2))
