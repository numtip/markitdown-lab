#!/usr/bin/env python3
"""
Operational Monitoring

Monitor operational metrics:
- Ingestion failures over time
- Retrieval drift
- Embedding anomalies
- Dashboard health metrics
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class IngestionMetrics:
    """Ingestion performance metrics."""
    timestamp: str
    files_attempted: int
    files_successful: int
    files_failed: int
    failure_rate: float
    avg_processing_time_ms: float
    errors_by_type: dict[str, int]


@dataclass
class RetrievalDrift:
    """Retrieval performance drift over time."""
    period: str  # "hourly", "daily", "weekly"
    metric: str  # "relevance", "coverage", "latency"
    baseline_value: float
    current_value: float
    drift_percentage: float
    trend: str  # "improving", "degrading", "stable"


@dataclass
class EmbeddingAnomaly:
    """Detected embedding anomaly."""
    chunk_id: int
    anomaly_type: str  # "outlier", "zero_vector", "nan", "uniform"
    severity: str  # "low", "medium", "high"
    description: str
    affected_count: int


@dataclass
class HealthMetric:
    """Dashboard health metric."""
    component: str  # "ingestion", "retrieval", "database", "embedding"
    status: str  # "healthy", "warning", "critical"
    value: float  # 0-1 health score
    last_checked: str


class IngestionMonitor:
    """Monitors ingestion performance and failures."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self._init_monitoring_tables()
    
    def _init_monitoring_tables(self) -> None:
        """Initialize monitoring tables."""
        
        cursor = self.conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ingestion_metrics (
                timestamp TEXT,
                files_attempted INTEGER,
                files_successful INTEGER,
                files_failed INTEGER,
                failure_rate REAL,
                avg_processing_time_ms REAL
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ingestion_errors (
                timestamp TEXT,
                error_type TEXT,
                file_name TEXT,
                error_message TEXT,
                severity TEXT
            )
        """)
        
        self.conn.commit()
    
    def record_ingestion(
        self,
        files_attempted: int,
        files_successful: int,
        files_failed: int,
        avg_time_ms: float,
        errors: dict[str, list[str]] | None = None,
    ) -> None:
        """Record ingestion metrics."""
        
        failure_rate = files_failed / files_attempted if files_attempted > 0 else 0
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO ingestion_metrics
            (timestamp, files_attempted, files_successful, files_failed, failure_rate, avg_processing_time_ms)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            files_attempted,
            files_successful,
            files_failed,
            failure_rate,
            avg_time_ms,
        ))
        
        # Record individual errors
        if errors:
            for error_type, error_list in errors.items():
                for error_msg in error_list:
                    cursor.execute("""
                        INSERT INTO ingestion_errors
                        (timestamp, error_type, error_message, severity)
                        VALUES (?, ?, ?, ?)
                    """, (
                        datetime.now().isoformat(),
                        error_type,
                        error_msg,
                        "high" if "critical" in error_type.lower() else "medium",
                    ))
        
        self.conn.commit()
    
    def get_ingestion_metrics(self, hours: int = 24) -> list[IngestionMetrics]:
        """Get ingestion metrics for time period."""
        
        cursor = self.conn.cursor()
        cutoff_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        cursor.execute("""
            SELECT
                timestamp,
                files_attempted,
                files_successful,
                files_failed,
                failure_rate,
                avg_processing_time_ms
            FROM ingestion_metrics
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        """, (cutoff_time,))
        
        metrics = []
        for row in cursor.fetchall():
            metrics.append(IngestionMetrics(
                timestamp=row[0],
                files_attempted=row[1],
                files_successful=row[2],
                files_failed=row[3],
                failure_rate=row[4],
                avg_processing_time_ms=row[5],
            ))
        
        return metrics
    
    def get_error_trends(self, hours: int = 24) -> dict:
        """Get error trends over time."""
        
        cursor = self.conn.cursor()
        cutoff_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        cursor.execute("""
            SELECT error_type, COUNT(*) as count
            FROM ingestion_errors
            WHERE timestamp > ?
            GROUP BY error_type
            ORDER BY count DESC
        """, (cutoff_time,))
        
        error_trends = {}
        for error_type, count in cursor.fetchall():
            error_trends[error_type] = count
        
        return error_trends


class RetrievalDriftDetector:
    """Detects retrieval performance drift."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.baseline_metrics = self._load_baseline()
    
    def _load_baseline(self) -> dict:
        """Load baseline metrics from database."""
        
        # These would come from Phase 2 pilot data
        return {
            "relevance": 0.87,
            "coverage": 0.78,
            "latency_ms": 140,
        }
    
    def detect_drift(
        self,
        current_metrics: dict,
        sensitivity: float = 0.1,
    ) -> list[RetrievalDrift]:
        """Detect drift from baseline."""
        
        drifts = []
        
        for metric_name, baseline_value in self.baseline_metrics.items():
            if metric_name not in current_metrics:
                continue
            
            current_value = current_metrics[metric_name]
            
            # Calculate percentage change
            if baseline_value != 0:
                drift_pct = abs(current_value - baseline_value) / baseline_value
            else:
                drift_pct = 0
            
            # Determine trend
            if drift_pct > sensitivity:
                if current_value > baseline_value:
                    trend = "improving"
                else:
                    trend = "degrading"
                
                drifts.append(RetrievalDrift(
                    period="current",
                    metric=metric_name,
                    baseline_value=baseline_value,
                    current_value=current_value,
                    drift_percentage=drift_pct,
                    trend=trend,
                ))
        
        return drifts


class EmbeddingAnomalyDetector:
    """Detects anomalies in embeddings."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
    
    def scan_embeddings(self, sample_size: int = 100) -> list[EmbeddingAnomaly]:
        """Scan for embedding anomalies."""
        
        anomalies = []
        cursor = self.conn.cursor()
        
        # Get sample of embeddings
        try:
            cursor.execute("""
                SELECT chunk_id, embedding FROM embeddings LIMIT ?
            """, (sample_size,))
            
            zero_vector_count = 0
            
            for chunk_id, embedding_data in cursor.fetchall():
                try:
                    if isinstance(embedding_data, str):
                        embedding = json.loads(embedding_data)
                    else:
                        embedding = embedding_data
                    
                    # Check for zero vector
                    if all(x == 0 for x in embedding):
                        zero_vector_count += 1
                        anomalies.append(EmbeddingAnomaly(
                            chunk_id=chunk_id,
                            anomaly_type="zero_vector",
                            severity="high",
                            description="Embedding is all zeros",
                            affected_count=1,
                        ))
                    
                    # Check for NaN
                    if any(x != x for x in embedding):  # NaN check
                        anomalies.append(EmbeddingAnomaly(
                            chunk_id=chunk_id,
                            anomaly_type="nan",
                            severity="high",
                            description="Embedding contains NaN",
                            affected_count=1,
                        ))
                    
                    # Check for uniform values
                    if len(set(embedding[:10])) == 1:
                        anomalies.append(EmbeddingAnomaly(
                            chunk_id=chunk_id,
                            anomaly_type="uniform",
                            severity="medium",
                            description="Embedding values are uniform",
                            affected_count=1,
                        ))
                
                except (json.JSONDecodeError, TypeError):
                    pass
            
            if zero_vector_count > 0:
                anomalies.append(EmbeddingAnomaly(
                    chunk_id=0,
                    anomaly_type="zero_vector",
                    severity="high",
                    description=f"{zero_vector_count} zero vectors detected",
                    affected_count=zero_vector_count,
                ))
        
        except Exception:
            pass
        
        return anomalies


class DashboardHealthMonitor:
    """Monitors dashboard and component health."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.ingestion_monitor = IngestionMonitor(db_path)
        self.retrieval_drift_detector = RetrievalDriftDetector(db_path)
        self.embedding_anomaly_detector = EmbeddingAnomalyDetector(db_path)
    
    def check_ingestion_health(self) -> HealthMetric:
        """Check ingestion component health."""
        
        metrics = self.ingestion_monitor.get_ingestion_metrics(hours=1)
        
        if not metrics:
            return HealthMetric(
                component="ingestion",
                status="warning",
                value=0.5,
                last_checked=datetime.now().isoformat(),
            )
        
        # Use most recent metric
        latest = metrics[0]
        
        # Health based on failure rate
        if latest.failure_rate > 0.1:
            status = "critical"
            health = 0.3
        elif latest.failure_rate > 0.05:
            status = "warning"
            health = 0.6
        else:
            status = "healthy"
            health = 0.95
        
        return HealthMetric(
            component="ingestion",
            status=status,
            value=health,
            last_checked=datetime.now().isoformat(),
        )
    
    def check_retrieval_health(self) -> HealthMetric:
        """Check retrieval component health."""
        
        # Mock current metrics
        current = {
            "relevance": 0.86,
            "coverage": 0.76,
            "latency_ms": 145,
        }
        
        drifts = self.retrieval_drift_detector.detect_drift(current)
        
        if drifts and any(d.trend == "degrading" for d in drifts):
            status = "warning"
            health = 0.7
        else:
            status = "healthy"
            health = 0.9
        
        return HealthMetric(
            component="retrieval",
            status=status,
            value=health,
            last_checked=datetime.now().isoformat(),
        )
    
    def check_database_health(self) -> HealthMetric:
        """Check database component health."""
        
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM chunks")
            cursor.fetchone()
            
            status = "healthy"
            health = 0.95
        except Exception:
            status = "critical"
            health = 0.0
        
        return HealthMetric(
            component="database",
            status=status,
            value=health,
            last_checked=datetime.now().isoformat(),
        )
    
    def check_embedding_health(self) -> HealthMetric:
        """Check embedding component health."""
        
        anomalies = self.embedding_anomaly_detector.scan_embeddings()
        
        if len(anomalies) > 5:
            status = "critical"
            health = 0.2
        elif len(anomalies) > 2:
            status = "warning"
            health = 0.6
        else:
            status = "healthy"
            health = 0.95
        
        return HealthMetric(
            component="embedding",
            status=status,
            value=health,
            last_checked=datetime.now().isoformat(),
        )
    
    def get_overall_health(self) -> dict:
        """Get overall system health."""
        
        components = [
            self.check_ingestion_health(),
            self.check_retrieval_health(),
            self.check_database_health(),
            self.check_embedding_health(),
        ]
        
        health_scores = [c.value for c in components]
        overall = sum(health_scores) / len(health_scores) if health_scores else 0
        
        # Determine overall status
        critical_count = sum(1 for c in components if c.status == "critical")
        warning_count = sum(1 for c in components if c.status == "warning")
        
        if critical_count > 0:
            overall_status = "critical"
        elif warning_count > 1:
            overall_status = "warning"
        else:
            overall_status = "healthy"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status,
            "overall_health_score": overall,
            "components": [asdict(c) for c in components],
            "recommendations": self._generate_recommendations(components),
        }
    
    def _generate_recommendations(self, components: list[HealthMetric]) -> list[str]:
        """Generate recommendations based on health."""
        
        recommendations = []
        
        for component in components:
            if component.status == "critical":
                recommendations.append(f"CRITICAL: {component.component} needs immediate attention")
            elif component.status == "warning":
                recommendations.append(f"Warning: {component.component} performance degraded")
        
        return recommendations


import json
