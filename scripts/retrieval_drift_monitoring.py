"""
Retrieval Drift Monitoring - Embedding aging, duplicate drift, inconsistency, context dilution.

Tracks:
- Embedding aging (older embeddings may drift from newer documents)
- Duplicate cluster drift (duplicates becoming less similar over time)
- Retrieval inconsistency (same query returns different results)
- Context dilution (more content makes specific queries harder)
"""

import sqlite3
import json
import hashlib
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple


class DriftType(Enum):
    """Types of retrieval drift."""
    EMBEDDING_AGING = "embedding_aging"         # Embeddings degrading over time
    CLUSTER_DRIFT = "cluster_drift"             # Duplicate clusters separating
    INCONSISTENCY = "inconsistency"             # Same query different results
    CONTEXT_DILUTION = "context_dilution"       # Too much content confuses ranking


class DriftSeverity(Enum):
    """Severity of drift detected."""
    NONE = "none"                               # No significant drift
    MINOR = "minor"                             # <5% degradation
    MODERATE = "moderate"                       # 5-15% degradation
    SIGNIFICANT = "significant"                 # 15-30% degradation
    CRITICAL = "critical"                       # >30% degradation


@dataclass
class EmbeddingAgingMetrics:
    """Metrics for embedding aging."""
    chunk_id: int
    ingestion_date: str
    embedding_hash: str
    current_age_days: int
    baseline_similarity: float       # Similarity when new
    current_similarity: float        # Similarity now
    degradation_rate: float          # % per day
    age_category: str                # "fresh" / "stable" / "aging" / "stale"


@dataclass
class DuplicateClusterDrift:
    """Drift in duplicate clusters."""
    cluster_id: str
    member_count: int
    ingestion_span_days: int        # Time span from first to last in cluster
    avg_internal_similarity: float  # Average similarity within cluster
    external_contamination: float   # % of non-duplicates in cluster
    cohesion_trend: float           # Change in cohesion over time


@dataclass
class RetrieverInconsistency:
    """Inconsistency in retrieval results."""
    query_id: str
    query_text: str
    test_count: int
    retrieval_variance: float       # Standard deviation in ranking
    top_result_stability: float     # How often top result changes (0-1)
    position_variance: Dict[int, float] = field(default_factory=dict)  # Per-position variance


@dataclass
class ContextDilutionMetrics:
    """Context dilution measurements."""
    query_id: str
    query_text: str
    corpus_size_baseline: int       # When query was first tested
    corpus_size_current: int        # Current corpus size
    corpus_growth_pct: float        # % increase
    relevance_at_baseline: float    # Relevance when corpus was baseline
    relevance_at_current: float     # Relevance with current corpus
    relevance_degradation: float    # % drop in relevance


@dataclass
class RetrievalDriftAlert:
    """Alert for detected drift."""
    alert_id: str
    timestamp: str
    drift_type: str                 # Type of drift detected
    severity: str                   # NONE to CRITICAL
    affected_items: int             # How many items affected
    impact_description: str
    recommended_action: str
    urgency: str                    # "low" / "medium" / "high" / "critical"


class EmbeddingAgingTracker:
    """Track embedding degradation over time."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS embedding_aging (
                aging_id TEXT PRIMARY KEY,
                chunk_id INT,
                ingestion_date TEXT,
                embedding_hash TEXT,
                current_age_days INT,
                baseline_similarity REAL,
                current_similarity REAL,
                degradation_rate REAL,
                age_category TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_aging(self, metrics: EmbeddingAgingMetrics) -> EmbeddingAgingMetrics:
        """Record embedding aging metrics."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        aging_id = f"age_{metrics.chunk_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO embedding_aging
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            aging_id,
            metrics.chunk_id,
            metrics.ingestion_date,
            metrics.embedding_hash,
            metrics.current_age_days,
            metrics.baseline_similarity,
            metrics.current_similarity,
            metrics.degradation_rate,
            metrics.age_category,
            now
        ))
        
        conn.commit()
        conn.close()
        return metrics
    
    def calculate_degradation(
        self,
        chunk_id: int,
        ingestion_date: str,
        baseline_similarity: float,
        current_similarity: float
    ) -> EmbeddingAgingMetrics:
        """Calculate embedding degradation."""
        
        now = datetime.now()
        ingestion = datetime.fromisoformat(ingestion_date)
        age_days = (now - ingestion).days
        
        # Categorize age
        if age_days < 1:
            age_category = "fresh"
        elif age_days < 7:
            age_category = "stable"
        elif age_days < 30:
            age_category = "aging"
        else:
            age_category = "stale"
        
        # Calculate degradation rate
        if age_days == 0:
            degradation_rate = 0.0
        else:
            degradation_rate = (baseline_similarity - current_similarity) / age_days
        
        # Create embedding hash for tracking
        embedding_hash = hashlib.md5(
            f"{chunk_id}_{ingestion_date}".encode()
        ).hexdigest()
        
        metrics = EmbeddingAgingMetrics(
            chunk_id=chunk_id,
            ingestion_date=ingestion_date,
            embedding_hash=embedding_hash,
            current_age_days=age_days,
            baseline_similarity=baseline_similarity,
            current_similarity=current_similarity,
            degradation_rate=degradation_rate,
            age_category=age_category
        )
        
        return self.record_aging(metrics)
    
    def get_aging_summary(self) -> Dict:
        """Get summary of embedding aging."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT age_category, COUNT(*), AVG(degradation_rate), AVG(current_similarity)
            FROM embedding_aging
            GROUP BY age_category
        ''')
        
        rows = c.fetchall()
        conn.close()
        
        summary = {}
        for category, count, avg_degradation, avg_similarity in rows:
            summary[category] = {
                "count": count,
                "avg_degradation_rate": avg_degradation or 0.0,
                "avg_current_similarity": avg_similarity or 0.0
            }
        
        return summary


class DuplicateClusterDriftTracker:
    """Track drift in duplicate clusters."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS cluster_drift (
                drift_id TEXT PRIMARY KEY,
                cluster_id TEXT,
                member_count INT,
                ingestion_span_days INT,
                avg_internal_similarity REAL,
                external_contamination REAL,
                cohesion_trend REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_cluster_drift(self, drift: DuplicateClusterDrift) -> DuplicateClusterDrift:
        """Record duplicate cluster drift."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        drift_id = f"cdrift_{drift.cluster_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO cluster_drift
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            drift_id,
            drift.cluster_id,
            drift.member_count,
            drift.ingestion_span_days,
            drift.avg_internal_similarity,
            drift.external_contamination,
            drift.cohesion_trend,
            now
        ))
        
        conn.commit()
        conn.close()
        return drift
    
    def detect_cluster_separation(
        self,
        cluster_id: str,
        member_count: int,
        ingestion_span_days: int,
        avg_similarity: float,
        contamination_pct: float
    ) -> Optional[DuplicateClusterDrift]:
        """Detect if cluster is drifting (separating)."""
        
        # Determine trend
        if avg_similarity < 0.7:  # Poor cohesion
            cohesion_trend = -0.15  # Drifting apart
        elif avg_similarity < 0.8:
            cohesion_trend = -0.05  # Slightly drifting
        else:
            cohesion_trend = 0.0    # Stable
        
        drift = DuplicateClusterDrift(
            cluster_id=cluster_id,
            member_count=member_count,
            ingestion_span_days=ingestion_span_days,
            avg_internal_similarity=avg_similarity,
            external_contamination=contamination_pct,
            cohesion_trend=cohesion_trend
        )
        
        return self.record_cluster_drift(drift)


class RetrievalInconsistencyDetector:
    """Detect inconsistency in retrieval results."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS retrieval_inconsistency (
                inconsistency_id TEXT PRIMARY KEY,
                query_id TEXT,
                query_text TEXT,
                test_count INT,
                retrieval_variance REAL,
                top_result_stability REAL,
                position_variance TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_inconsistency(self, metrics: RetrieverInconsistency) -> RetrieverInconsistency:
        """Record retrieval inconsistency."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        inconsistency_id = f"incon_{metrics.query_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO retrieval_inconsistency
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            inconsistency_id,
            metrics.query_id,
            metrics.query_text,
            metrics.test_count,
            metrics.retrieval_variance,
            metrics.top_result_stability,
            json.dumps(metrics.position_variance),
            now
        ))
        
        conn.commit()
        conn.close()
        return metrics
    
    def detect_inconsistency(
        self,
        query_id: str,
        query_text: str,
        test_retrievals: List[List[int]]  # List of retrieval results (chunk IDs)
    ) -> RetrieverInconsistency:
        """Detect inconsistency in repeated retrievals."""
        
        if not test_retrievals or len(test_retrievals) < 2:
            return RetrieverInconsistency(
                query_id=query_id,
                query_text=query_text,
                test_count=len(test_retrievals),
                retrieval_variance=0.0,
                top_result_stability=1.0
            )
        
        # Calculate position variance
        position_variance = {}
        top_results = [r[0] if r else None for r in test_retrievals]
        stable_count = sum(1 for tr in top_results if tr == top_results[0])
        top_result_stability = stable_count / len(top_results) if top_results else 1.0
        
        # Overall retrieval variance (std dev of top position change)
        position_changes = []
        for i, retrieval in enumerate(test_retrievals[1:]):
            prev_retrieval = test_retrievals[i]
            if retrieval and prev_retrieval:
                change = abs(
                    (prev_retrieval[0] if prev_retrieval else 999) - 
                    (retrieval[0] if retrieval else 999)
                )
                position_changes.append(change)
        
        retrieval_variance = sum(position_changes) / len(position_changes) if position_changes else 0.0
        
        metrics = RetrieverInconsistency(
            query_id=query_id,
            query_text=query_text,
            test_count=len(test_retrievals),
            retrieval_variance=retrieval_variance,
            top_result_stability=top_result_stability
        )
        
        return self.record_inconsistency(metrics)


class ContextDilutionMonitor:
    """Monitor context dilution as corpus grows."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS context_dilution (
                dilution_id TEXT PRIMARY KEY,
                query_id TEXT,
                query_text TEXT,
                corpus_size_baseline INT,
                corpus_size_current INT,
                corpus_growth_pct REAL,
                relevance_at_baseline REAL,
                relevance_at_current REAL,
                relevance_degradation REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_dilution(self, metrics: ContextDilutionMetrics) -> ContextDilutionMetrics:
        """Record context dilution metrics."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        dilution_id = f"dil_{metrics.query_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO context_dilution
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            dilution_id,
            metrics.query_id,
            metrics.query_text,
            metrics.corpus_size_baseline,
            metrics.corpus_size_current,
            metrics.corpus_growth_pct,
            metrics.relevance_at_baseline,
            metrics.relevance_at_current,
            metrics.relevance_degradation,
            now
        ))
        
        conn.commit()
        conn.close()
        return metrics
    
    def measure_dilution(
        self,
        query_id: str,
        query_text: str,
        corpus_size_baseline: int,
        corpus_size_current: int,
        relevance_baseline: float,
        relevance_current: float
    ) -> ContextDilutionMetrics:
        """Measure context dilution impact."""
        
        if corpus_size_baseline == 0:
            growth_pct = 0.0
        else:
            growth_pct = (corpus_size_current - corpus_size_baseline) / corpus_size_baseline * 100
        
        degradation = relevance_baseline - relevance_current
        
        metrics = ContextDilutionMetrics(
            query_id=query_id,
            query_text=query_text,
            corpus_size_baseline=corpus_size_baseline,
            corpus_size_current=corpus_size_current,
            corpus_growth_pct=growth_pct,
            relevance_at_baseline=relevance_baseline,
            relevance_at_current=relevance_current,
            relevance_degradation=degradation
        )
        
        return self.record_dilution(metrics)


class RetrievalDriftAlertEngine:
    """Generate alerts for detected drift."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS drift_alerts (
                alert_id TEXT PRIMARY KEY,
                timestamp TEXT,
                drift_type TEXT,
                severity TEXT,
                affected_items INT,
                impact_description TEXT,
                recommended_action TEXT,
                urgency TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_alert(self, alert: RetrievalDriftAlert) -> RetrievalDriftAlert:
        """Create drift alert."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        c.execute('''
            INSERT INTO drift_alerts
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert.alert_id,
            alert.timestamp,
            alert.drift_type,
            alert.severity,
            alert.affected_items,
            alert.impact_description,
            alert.recommended_action,
            alert.urgency,
            now
        ))
        
        conn.commit()
        conn.close()
        return alert
    
    def generate_alert(
        self,
        drift_type: str,
        severity: str,
        affected_items: int,
        impact: str,
        action: str
    ) -> RetrievalDriftAlert:
        """Generate alert for drift detection."""
        
        # Determine urgency
        if severity == DriftSeverity.CRITICAL.value:
            urgency = "critical"
        elif severity == DriftSeverity.SIGNIFICANT.value:
            urgency = "high"
        elif severity == DriftSeverity.MODERATE.value:
            urgency = "medium"
        else:
            urgency = "low"
        
        alert = RetrievalDriftAlert(
            alert_id=f"alert_{drift_type}_{int(datetime.now().timestamp())}",
            timestamp=datetime.now().isoformat(),
            drift_type=drift_type,
            severity=severity,
            affected_items=affected_items,
            impact_description=impact,
            recommended_action=action,
            urgency=urgency
        )
        
        return self.create_alert(alert)


class RetrievalDriftMonitoringEngine:
    """Master orchestrator for retrieval drift monitoring."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.embedding_aging = EmbeddingAgingTracker(db_path)
        self.cluster_drift = DuplicateClusterDriftTracker(db_path)
        self.inconsistency = RetrievalInconsistencyDetector(db_path)
        self.context_dilution = ContextDilutionMonitor(db_path)
        self.alerts = RetrievalDriftAlertEngine(db_path)
    
    def generate_drift_summary(self, hours: int = 24) -> Dict:
        """Generate comprehensive drift summary."""
        return {
            "period_hours": hours,
            "summary": "Retrieval drift monitoring available through component trackers",
            "components": [
                "embedding_aging",
                "cluster_drift",
                "inconsistency_detection",
                "context_dilution",
                "alerts"
            ]
        }


if __name__ == "__main__":
    # Example usage
    db_path = "output/index.db"
    
    engine = RetrievalDriftMonitoringEngine(db_path)
    summary = engine.generate_drift_summary(24)
    print(json.dumps(summary, indent=2))
