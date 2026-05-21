"""
Stability Testing Framework

Long-running reliability tests for production readiness:
- 24-hour ingest/retrieve cycles
- Database growth analysis
- Memory usage tracking
- Embedding consistency verification
- Performance drift monitoring
"""

import sqlite3
import time
import psutil
import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum


class StabilityTestStatus(Enum):
    """Test execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    DEGRADED = "degraded"


class MemoryTrend(Enum):
    """Memory usage trend"""
    STABLE = "stable"
    INCREASING = "increasing"
    FLUCTUATING = "fluctuating"
    CRITICAL = "critical"


@dataclass
class MemoryMetrics:
    """Memory usage snapshot"""
    timestamp: str
    rss_mb: float  # Resident set size
    vms_mb: float  # Virtual memory size
    percent: float  # CPU memory percent
    process_count: int


@dataclass
class PerformanceSnapshot:
    """Performance metrics at point in time"""
    timestamp: str
    ingestion_rate_files_per_sec: float
    retrieval_latency_ms: float
    db_query_latency_ms: float
    avg_chunk_size_bytes: int
    avg_retrieval_matches: int


@dataclass
class DatabaseGrowth:
    """Database growth metrics"""
    timestamp: str
    total_files: int
    total_chunks: int
    db_size_mb: float
    avg_chunk_size_bytes: int
    duplicate_count: int
    storage_efficiency: float  # (logical / physical) ratio


@dataclass
class EmbeddingConsistency:
    """Embedding stability check"""
    timestamp: str
    chunk_id: int
    embedding_hash: str
    dimension: int
    is_valid: bool
    anomaly_flags: List[str] = field(default_factory=list)


@dataclass
class StabilityTestRun:
    """Complete 24h test run record"""
    test_id: str
    start_time: str
    end_time: Optional[str]
    status: str
    duration_seconds: int
    total_ingestions: int
    total_queries: int
    files_processed: int
    chunks_processed: int
    memory_peak_mb: float
    memory_avg_mb: float
    memory_trend: str
    performance_drift_percent: float
    embedding_anomalies: int
    db_size_growth_mb: float
    issues_detected: List[str] = field(default_factory=list)
    findings: Dict = field(default_factory=dict)


class MemoryAnalyzer:
    """Track and analyze memory usage patterns"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.samples: List[MemoryMetrics] = []
        self.process = psutil.Process()
        self._ensure_tables()

    def _ensure_tables(self):
        """Create memory tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_metrics (
                timestamp TEXT PRIMARY KEY,
                rss_mb REAL,
                vms_mb REAL,
                percent REAL,
                process_count INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def record_sample(self) -> MemoryMetrics:
        """Record current memory state"""
        mem_info = self.process.memory_info()
        metrics = MemoryMetrics(
            timestamp=datetime.now().isoformat(),
            rss_mb=mem_info.rss / (1024 * 1024),
            vms_mb=mem_info.vms / (1024 * 1024),
            percent=self.process.memory_percent(),
            process_count=len(psutil.Process().children(recursive=True)),
        )
        self.samples.append(metrics)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO memory_metrics VALUES (?, ?, ?, ?, ?)
        """, (metrics.timestamp, metrics.rss_mb, metrics.vms_mb,
              metrics.percent, metrics.process_count))
        conn.commit()
        conn.close()

        return metrics

    def get_memory_trend(self) -> Tuple[MemoryTrend, float]:
        """Analyze memory trend"""
        if len(self.samples) < 3:
            return MemoryTrend.STABLE, 0.0

        # Calculate trend
        values = [s.rss_mb for s in self.samples[-10:]]
        avg = sum(values) / len(values)
        max_val = max(values)
        min_val = min(values)

        # Check for growth
        early = sum(values[:3]) / 3
        late = sum(values[-3:]) / 3
        growth_rate = ((late - early) / early * 100) if early > 0 else 0

        if max_val > 1000:
            return MemoryTrend.CRITICAL, growth_rate

        if growth_rate > 5:
            return MemoryTrend.INCREASING, growth_rate

        if (max_val - min_val) > avg * 0.3:
            return MemoryTrend.FLUCTUATING, growth_rate

        return MemoryTrend.STABLE, growth_rate

    def get_summary(self) -> Dict:
        """Get memory statistics"""
        if not self.samples:
            return {}

        values = [s.rss_mb for s in self.samples]
        return {
            "peak_mb": max(values),
            "average_mb": sum(values) / len(values),
            "min_mb": min(values),
            "samples": len(self.samples),
            "trend": self.get_memory_trend()[0].value,
            "growth_rate_percent": self.get_memory_trend()[1],
        }


class PerformanceDriftDetector:
    """Detect performance degradation over time"""

    def __init__(self, db_path: Path, baseline: Dict = None):
        self.db_path = db_path
        self.baseline = baseline or {
            "ingestion_rate": 10.0,  # files/sec
            "retrieval_latency": 150.0,  # ms
            "db_query_latency": 50.0,  # ms
        }
        self.snapshots: List[PerformanceSnapshot] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create performance tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS performance_snapshots (
                timestamp TEXT PRIMARY KEY,
                ingestion_rate REAL,
                retrieval_latency REAL,
                db_query_latency REAL,
                avg_chunk_size INTEGER,
                avg_retrieval_matches INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def record_snapshot(self, ingestion_rate: float, retrieval_latency: float,
                       db_latency: float, chunk_size: int = 0,
                       matches: int = 0) -> PerformanceSnapshot:
        """Record performance metrics"""
        snapshot = PerformanceSnapshot(
            timestamp=datetime.now().isoformat(),
            ingestion_rate_files_per_sec=ingestion_rate,
            retrieval_latency_ms=retrieval_latency,
            db_query_latency_ms=db_latency,
            avg_chunk_size_bytes=chunk_size,
            avg_retrieval_matches=matches,
        )
        self.snapshots.append(snapshot)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO performance_snapshots VALUES (?, ?, ?, ?, ?, ?)
        """, (snapshot.timestamp, snapshot.ingestion_rate_files_per_sec,
              snapshot.retrieval_latency_ms, snapshot.db_query_latency_ms,
              snapshot.avg_chunk_size_bytes, snapshot.avg_retrieval_matches))
        conn.commit()
        conn.close()

        return snapshot

    def detect_drift(self, sensitivity: float = 0.1) -> List[Dict]:
        """Detect performance drift from baseline"""
        drifts = []

        if len(self.snapshots) < 2:
            return drifts

        # Check each metric
        metrics = [
            ("ingestion_rate_files_per_sec", "ingestion_rate", True),  # Higher is better
            ("retrieval_latency_ms", "retrieval_latency", False),  # Lower is better
            ("db_query_latency_ms", "db_query_latency", False),  # Lower is better
        ]

        for field_name, baseline_key, higher_is_better in metrics:
            values = [getattr(s, field_name) for s in self.snapshots[-10:]]
            if not values or baseline_key not in self.baseline:
                continue

            avg_current = sum(values) / len(values)
            baseline_val = self.baseline[baseline_key]

            if baseline_val == 0:
                continue

            if higher_is_better:
                drift = (baseline_val - avg_current) / baseline_val * 100
            else:
                drift = (avg_current - baseline_val) / baseline_val * 100

            if abs(drift) > sensitivity * 100:
                drifts.append({
                    "metric": field_name,
                    "baseline": baseline_val,
                    "current": avg_current,
                    "drift_percent": drift,
                    "severity": "high" if abs(drift) > 30 else "medium",
                })

        return drifts

    def get_summary(self) -> Dict:
        """Get performance summary"""
        if not self.snapshots:
            return {}

        latest = self.snapshots[-1]
        drifts = self.detect_drift()

        return {
            "samples": len(self.snapshots),
            "latest_snapshot": asdict(latest),
            "drifts_detected": drifts,
            "degradation_count": len([d for d in drifts if d["severity"] == "high"]),
        }


class EmbeddingConsistencyChecker:
    """Verify embeddings remain consistent across cycles"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.embedding_hashes: Dict[int, str] = {}
        self._ensure_tables()

    def _ensure_tables(self):
        """Create embedding tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS embedding_consistency (
                timestamp TEXT,
                chunk_id INTEGER,
                embedding_hash TEXT,
                dimension INTEGER,
                is_valid INTEGER,
                anomaly_flags TEXT
            )
        """)
        conn.commit()
        conn.close()

    def check_chunk_embedding(self, chunk_id: int, embedding: List[float]) -> EmbeddingConsistency:
        """Check embedding validity and consistency"""
        timestamp = datetime.now().isoformat()
        anomalies = []

        # Check for zero vector
        if all(v == 0 for v in embedding):
            anomalies.append("zero_vector")

        # Check for NaN
        if any(v != v for v in embedding):
            anomalies.append("nan_values")

        # Check for uniform values
        if len(set(embedding[:10])) == 1:
            anomalies.append("uniform_values")

        # Calculate hash
        emb_bytes = bytes(embedding)
        emb_hash = hashlib.sha256(emb_bytes).hexdigest()[:8]

        # Check consistency with previous
        if chunk_id in self.embedding_hashes:
            if self.embedding_hashes[chunk_id] != emb_hash:
                anomalies.append("hash_mismatch")

        self.embedding_hashes[chunk_id] = emb_hash
        is_valid = len(anomalies) == 0

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO embedding_consistency VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, chunk_id, emb_hash, len(embedding), int(is_valid),
              json.dumps(anomalies)))
        conn.commit()
        conn.close()

        return EmbeddingConsistency(
            timestamp=timestamp,
            chunk_id=chunk_id,
            embedding_hash=emb_hash,
            dimension=len(embedding),
            is_valid=is_valid,
            anomaly_flags=anomalies,
        )

    def get_anomaly_summary(self) -> Dict:
        """Get embedding anomalies"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        anomaly_types = {}
        cursor.execute("""
            SELECT anomaly_flags FROM embedding_consistency
            WHERE is_valid = 0
        """)

        for (flags_json,) in cursor.fetchall():
            flags = json.loads(flags_json) if flags_json else []
            for flag in flags:
                anomaly_types[flag] = anomaly_types.get(flag, 0) + 1

        conn.close()
        return anomaly_types


class DatabaseGrowthAnalyzer:
    """Track database growth patterns"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.snapshots: List[DatabaseGrowth] = []
        self._ensure_tables()

    def _ensure_tables(self):
        """Create growth tracking tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS db_growth (
                timestamp TEXT PRIMARY KEY,
                total_files INTEGER,
                total_chunks INTEGER,
                db_size_mb REAL,
                avg_chunk_size INTEGER,
                duplicate_count INTEGER,
                storage_efficiency REAL
            )
        """)
        conn.commit()
        conn.close()

    def record_growth(self) -> DatabaseGrowth:
        """Analyze current database state"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Count files and chunks
        cursor.execute("SELECT COUNT(*) FROM files")
        total_files = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]

        # Calculate total content size
        cursor.execute("SELECT SUM(LENGTH(content)) FROM chunks")
        logical_size = cursor.fetchone()[0] or 0

        # Get duplicate count
        cursor.execute("SELECT COUNT(*) FROM chunks WHERE duplicate_of IS NOT NULL")
        duplicate_count = cursor.fetchone()[0]

        conn.close()

        # Get physical DB size
        db_size_mb = self.db_path.stat().st_size / (1024 * 1024)

        # Calculate efficiency
        avg_chunk_size = logical_size // total_chunks if total_chunks > 0 else 0
        storage_efficiency = logical_size / (db_size_mb * 1024 * 1024) if db_size_mb > 0 else 1.0

        snapshot = DatabaseGrowth(
            timestamp=datetime.now().isoformat(),
            total_files=total_files,
            total_chunks=total_chunks,
            db_size_mb=db_size_mb,
            avg_chunk_size_bytes=avg_chunk_size,
            duplicate_count=duplicate_count,
            storage_efficiency=storage_efficiency,
        )

        self.snapshots.append(snapshot)

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO db_growth VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (snapshot.timestamp, snapshot.total_files, snapshot.total_chunks,
              snapshot.db_size_mb, snapshot.avg_chunk_size_bytes,
              snapshot.duplicate_count, snapshot.storage_efficiency))
        conn.commit()
        conn.close()

        return snapshot

    def get_growth_rate(self) -> Dict:
        """Analyze growth trends"""
        if len(self.snapshots) < 2:
            return {}

        first = self.snapshots[0]
        last = self.snapshots[-1]

        time_delta = (datetime.fromisoformat(last.timestamp) -
                     datetime.fromisoformat(first.timestamp)).total_seconds() / 3600

        if time_delta == 0:
            return {}

        return {
            "files_per_hour": (last.total_files - first.total_files) / time_delta,
            "chunks_per_hour": (last.total_chunks - first.total_chunks) / time_delta,
            "db_growth_mb_per_hour": (last.db_size_mb - first.db_size_mb) / time_delta,
            "duplicate_growth": last.duplicate_count - first.duplicate_count,
            "storage_efficiency_trend": last.storage_efficiency - first.storage_efficiency,
        }

    def get_summary(self) -> Dict:
        """Get database growth summary"""
        if not self.snapshots:
            return {}

        latest = self.snapshots[-1]
        growth_rate = self.get_growth_rate()

        return {
            "current_state": asdict(latest),
            "growth_rate": growth_rate,
            "projections_24h": {
                "projected_db_size_mb": (
                    latest.db_size_mb +
                    growth_rate.get("db_growth_mb_per_hour", 0) * 24
                ),
            } if growth_rate else {},
        }


class StabilityTestRunner:
    """Orchestrate 24-hour stability tests"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.memory_analyzer = MemoryAnalyzer(db_path)
        self.performance_detector = PerformanceDriftDetector(db_path)
        self.embedding_checker = EmbeddingConsistencyChecker(db_path)
        self.db_growth_analyzer = DatabaseGrowthAnalyzer(db_path)
        self.test_runs: List[StabilityTestRun] = []

    def start_test_run(self, test_id: str) -> StabilityTestRun:
        """Begin 24h test run"""
        run = StabilityTestRun(
            test_id=test_id,
            start_time=datetime.now().isoformat(),
            end_time=None,
            status=StabilityTestStatus.RUNNING.value,
            duration_seconds=0,
            total_ingestions=0,
            total_queries=0,
            files_processed=0,
            chunks_processed=0,
            memory_peak_mb=0.0,
            memory_avg_mb=0.0,
            memory_trend="stable",
            performance_drift_percent=0.0,
            embedding_anomalies=0,
            db_size_growth_mb=0.0,
        )
        return run

    def complete_test_run(self, run: StabilityTestRun) -> StabilityTestRun:
        """Finalize test run with analysis"""
        end_time = datetime.now()
        start_time = datetime.fromisoformat(run.start_time)
        duration = (end_time - start_time).total_seconds()

        # Collect metrics
        memory_summary = self.memory_analyzer.get_summary()
        performance_summary = self.performance_detector.get_summary()
        embedding_summary = self.embedding_checker.get_anomaly_summary()
        growth_summary = self.db_growth_analyzer.get_summary()

        # Update run
        run.end_time = end_time.isoformat()
        run.duration_seconds = int(duration)
        run.memory_peak_mb = memory_summary.get("peak_mb", 0)
        run.memory_avg_mb = memory_summary.get("average_mb", 0)
        run.memory_trend = memory_summary.get("trend", "unknown")
        run.performance_drift_percent = max(
            abs(d["drift_percent"]) for d in performance_summary.get("drifts_detected", [])
        ) or 0.0
        run.embedding_anomalies = sum(embedding_summary.values())

        # Determine status
        if embedding_summary or performance_summary.get("drifts_detected"):
            run.status = StabilityTestStatus.DEGRADED.value
            run.issues_detected = list(embedding_summary.keys())

        run.findings = {
            "memory": memory_summary,
            "performance": performance_summary,
            "embeddings": embedding_summary,
            "growth": growth_summary,
        }

        self.test_runs.append(run)
        return run

    def get_test_summary(self) -> List[Dict]:
        """Get all test run summaries"""
        return [asdict(run) for run in self.test_runs]
