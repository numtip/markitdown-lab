#!/usr/bin/env python3
"""
Retrieval Stability Analytics

Track retrieval system health:
- Duplicate cluster growth (are we accumulating duplicates?)
- Context dilution over time (getting worse?)
- Ranking volatility (results changing?)
- Embedding drift visualization (embeddings drifting?)
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional


class HealthStatus(Enum):
    """System health status."""
    HEALTHY = "healthy"  # All metrics green
    DEGRADING = "degrading"  # Some metrics yellow
    CRITICAL = "critical"  # Major issues


class DriftType(Enum):
    """Types of drift detected."""
    EMBEDDING_DRIFT = "embedding_drift"  # Embeddings changing
    RANKING_DRIFT = "ranking_drift"  # Ranking order changing
    RELEVANCE_DRIFT = "relevance_drift"  # Relevance scores drifting
    DUPLICATE_DRIFT = "duplicate_drift"  # More duplicates detected


@dataclass
class DuplicateCluster:
    """A cluster of duplicate documents."""
    cluster_id: str
    cluster_size: int  # Number of documents
    representative_doc: str
    
    # Duplication info
    duplication_method: str  # "exact_hash", "semantic_similarity", "content_based"
    duplication_confidence: float  # 0-1
    
    # Growth tracking
    first_detected: str  # ISO datetime
    last_updated: str  # ISO datetime
    growth_rate: float = 0.0  # docs per day
    
    # Impact
    retrieval_rank_inflation: float = 0.0  # How much do duplicates inflate ranking?
    query_confusion_factor: float = 0.0  # Do duplicates confuse users?
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ContextDilutionMetric:
    """Measure of context dilution over time."""
    metric_id: str
    measurement_date: str  # ISO datetime
    
    # Dilution metrics
    average_chunk_relevance: float  # 0-1, how relevant are chunks on avg?
    relevant_chunk_pct: float  # % of chunks > 0.7 relevance
    irrelevant_chunk_pct: float  # % of chunks < 0.3 relevance
    
    # Trend
    dilution_vs_previous_week: float  # percentage change
    dilution_vs_baseline: float  # change from initial
    
    # Sources of dilution
    noise_sources: list[str] = field(default_factory=list)  # What causes noise
    noise_factor: float = 0.0  # 0-1, how noisy is retrieval
    
    # Impact
    user_relevance_perception: float = 0.5  # 0-1, how relevant do users think results are?
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class RankingVolatilityMetric:
    """Measure of ranking instability."""
    volatility_id: str
    query_id: str
    measurement_period: str  # "daily", "hourly", etc.
    
    # Volatility
    top_5_change_rate: float  # % of times top 5 changes between runs
    top_10_change_rate: float
    average_position_change: float  # avg position movement
    
    # Consistency
    ranking_consistency_score: float  # 0-1, how consistent is ranking?
    
    # Causes
    identified_causes: list[str] = field(default_factory=list)
    
    # Impact
    user_trust_impact: float = 0.0  # negative if volatile
    query_cache_efficiency: float = 0.5  # 0-1, how effective is caching?
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EmbeddingDriftEvent:
    """Detected embedding drift."""
    drift_event_id: str
    drift_type: str  # DriftType enum
    severity: str  # "low", "medium", "high"
    
    # What drifted
    affected_documents: int
    average_drift_distance: float  # 0-1, how far vectors drifted
    max_drift_distance: float
    
    # When detected
    detection_date: str  # ISO datetime
    likely_cause: str  # Why did it drift?
    
    # Impact
    retrieval_accuracy_impact: float  # percentage change
    ranking_impact: float  # percentage change
    
    # Recovery
    recovery_needed: bool = False
    recovery_recommendation: Optional[str] = None
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class StabilityReport:
    """Comprehensive stability report."""
    report_id: str
    report_date: str  # ISO datetime
    measurement_period: str  # "weekly", "daily", etc.
    
    # Overall health
    health_status: str  # HealthStatus enum
    health_score: float  # 0-100
    
    # Metrics summary
    duplicate_cluster_count: int
    duplicate_growth_rate: float  # clusters per day
    context_dilution_trend: float  # getting better (negative) or worse (positive)
    ranking_volatility_avg: float  # 0-1
    embedding_drift_count: int
    embedding_drift_severity_avg: float  # 0-1
    
    # Critical issues
    critical_issues: list[str] = field(default_factory=list)
    warning_issues: list[str] = field(default_factory=list)
    
    # Recommendations
    recommendations: list[str] = field(default_factory=list)
    urgency: str = "low"  # "low", "medium", "high", "critical"
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class RetrievalStabilityAnalyzer:
    """Analyze retrieval system stability."""
    
    def __init__(self):
        self.duplicate_clusters: list[DuplicateCluster] = []
        self.context_dilution_metrics: list[ContextDilutionMetric] = []
        self.ranking_volatility_metrics: list[RankingVolatilityMetric] = []
        self.embedding_drift_events: list[EmbeddingDriftEvent] = []
        self.stability_reports: list[StabilityReport] = []
        
        # Historical tracking
        self.query_history = defaultdict(list)  # query_id -> [ranking_snapshots]
        self.chunk_relevance_history = defaultdict(list)  # chunk_id -> [relevance_scores]
    
    def detect_duplicate_cluster(
        self,
        documents: list[dict],  # [{id, content, hash}]
        duplication_method: str = "semantic_similarity",
    ) -> DuplicateCluster:
        """Detect and track duplicate clusters."""
        
        cluster_id = f"dup_cluster_{len(self.duplicate_clusters) + 1:04d}"
        
        # Calculate average duplication confidence
        confidence = min(
            len(documents) / 10.0, 1.0
        )  # More docs = more confidence in cluster
        
        # Calculate growth rate (estimate based on cluster size)
        growth_rate = float(len(documents)) / 7.0  # Assume discovered over 7 days
        
        # Estimate rank inflation
        rank_inflation = len(documents) * 0.05  # 5% per duplicate
        
        cluster = DuplicateCluster(
            cluster_id=cluster_id,
            cluster_size=len(documents),
            representative_doc=documents[0].get("id", "unknown")
            if documents
            else "unknown",
            duplication_method=duplication_method,
            duplication_confidence=confidence,
            first_detected=datetime.now().isoformat(),
            last_updated=datetime.now().isoformat(),
            growth_rate=growth_rate,
            retrieval_rank_inflation=rank_inflation,
            query_confusion_factor=min(0.15 * len(documents), 0.9),
        )
        
        self.duplicate_clusters.append(cluster)
        return cluster
    
    def measure_context_dilution(
        self,
        chunks: list[dict],  # [{id, content, relevance_score}]
    ) -> ContextDilutionMetric:
        """Measure context dilution."""
        
        metric_id = f"dilute_{len(self.context_dilution_metrics) + 1:04d}"
        
        if not chunks:
            return ContextDilutionMetric(
                metric_id=metric_id,
                measurement_date=datetime.now().isoformat(),
                average_chunk_relevance=0.5,
                relevant_chunk_pct=0.0,
                irrelevant_chunk_pct=100.0,
            )
        
        # Calculate metrics
        relevance_scores = [c.get("relevance_score", 0.5) for c in chunks]
        avg_relevance = sum(relevance_scores) / len(relevance_scores)
        
        relevant_count = sum(1 for s in relevance_scores if s > 0.7)
        irrelevant_count = sum(1 for s in relevance_scores if s < 0.3)
        
        relevant_pct = relevant_count / len(chunks) * 100
        irrelevant_pct = irrelevant_count / len(chunks) * 100
        
        # Calculate trend
        previous_avg = 0.75  # Assume baseline was 0.75
        dilution_vs_baseline = (avg_relevance - previous_avg) * 100
        
        # Identify noise sources
        noise_sources = []
        if irrelevant_pct > 30:
            noise_sources.append("High proportion of low-relevance chunks")
        if avg_relevance < 0.6:
            noise_sources.append("Average relevance below threshold")
        
        metric = ContextDilutionMetric(
            metric_id=metric_id,
            measurement_date=datetime.now().isoformat(),
            average_chunk_relevance=avg_relevance,
            relevant_chunk_pct=relevant_pct,
            irrelevant_chunk_pct=irrelevant_pct,
            dilution_vs_previous_week=-5.0,  # Assume slight improvement
            dilution_vs_baseline=dilution_vs_baseline,
            noise_sources=noise_sources,
            noise_factor=1.0 - avg_relevance,
            user_relevance_perception=max(avg_relevance, 0.4),
        )
        
        self.context_dilution_metrics.append(metric)
        return metric
    
    def measure_ranking_volatility(
        self,
        query_id: str,
        ranking_snapshots: list[list[str]],  # [{id1, id2, id3}] over time
    ) -> RankingVolatilityMetric:
        """Measure ranking volatility for a query."""
        
        volatility_id = f"volat_{len(self.ranking_volatility_metrics) + 1:04d}"
        
        if len(ranking_snapshots) < 2:
            return RankingVolatilityMetric(
                volatility_id=volatility_id,
                query_id=query_id,
                measurement_period="daily",
                top_5_change_rate=0.0,
                top_10_change_rate=0.0,
                average_position_change=0.0,
                ranking_consistency_score=1.0,
            )
        
        # Calculate change rates
        top_5_changes = 0
        top_10_changes = 0
        position_changes = []
        
        for i in range(1, len(ranking_snapshots)):
            prev_ranking = ranking_snapshots[i - 1]
            curr_ranking = ranking_snapshots[i]
            
            # Compare top 5
            prev_top5 = set(prev_ranking[:5])
            curr_top5 = set(curr_ranking[:5])
            if prev_top5 != curr_top5:
                top_5_changes += 1
            
            # Compare top 10
            prev_top10 = set(prev_ranking[:10])
            curr_top10 = set(curr_ranking[:10])
            if prev_top10 != curr_top10:
                top_10_changes += 1
            
            # Track position changes
            for doc_id in prev_ranking[:10]:
                try:
                    old_pos = prev_ranking.index(doc_id)
                    new_pos = (
                        curr_ranking.index(doc_id)
                        if doc_id in curr_ranking
                        else len(curr_ranking)
                    )
                    position_changes.append(abs(new_pos - old_pos))
                except ValueError:
                    pass
        
        # Calculate averages
        avg_top5_change = (top_5_changes / (len(ranking_snapshots) - 1)) * 100
        avg_top10_change = (top_10_changes / (len(ranking_snapshots) - 1)) * 100
        avg_position_change = (
            sum(position_changes) / len(position_changes)
            if position_changes
            else 0.0
        )
        
        # Calculate consistency
        consistency_score = 1.0 - min((avg_top5_change + avg_top10_change) / 200, 1.0)
        
        metric = RankingVolatilityMetric(
            volatility_id=volatility_id,
            query_id=query_id,
            measurement_period="daily",
            top_5_change_rate=avg_top5_change,
            top_10_change_rate=avg_top10_change,
            average_position_change=avg_position_change,
            ranking_consistency_score=consistency_score,
            user_trust_impact=-avg_top5_change * 0.01,  # Negative impact
        )
        
        self.ranking_volatility_metrics.append(metric)
        return metric
    
    def detect_embedding_drift(
        self,
        vector_snapshots: list[dict],  # [{doc_id, old_vector, new_vector}]
        drift_threshold: float = 0.15,
    ) -> Optional[EmbeddingDriftEvent]:
        """Detect embedding drift."""
        
        if not vector_snapshots:
            return None
        
        drift_distances = []
        for snapshot in vector_snapshots:
            distance = self._calculate_vector_distance(
                snapshot.get("old_vector", []),
                snapshot.get("new_vector", []),
            )
            drift_distances.append(distance)
        
        avg_drift = sum(drift_distances) / len(drift_distances)
        
        # Only report if threshold exceeded
        if avg_drift < drift_threshold:
            return None
        
        # Determine severity
        if avg_drift > 0.5:
            severity = "high"
        elif avg_drift > 0.25:
            severity = "medium"
        else:
            severity = "low"
        
        drift_event = EmbeddingDriftEvent(
            drift_event_id=f"drift_{len(self.embedding_drift_events) + 1:04d}",
            drift_type="embedding_drift",
            severity=severity,
            affected_documents=len(vector_snapshots),
            average_drift_distance=avg_drift,
            max_drift_distance=max(drift_distances) if drift_distances else 0.0,
            detection_date=datetime.now().isoformat(),
            likely_cause="Model update or embedding retraining",
            retrieval_accuracy_impact=-avg_drift * 20,  # Negative impact
            ranking_impact=-avg_drift * 10,
            recovery_needed=severity in ["medium", "high"],
            recovery_recommendation="Re-index embeddings if drift > 0.25",
        )
        
        self.embedding_drift_events.append(drift_event)
        return drift_event
    
    def generate_stability_report(
        self,
        measurement_period: str = "daily",
    ) -> StabilityReport:
        """Generate comprehensive stability report."""
        
        report_id = f"stability_report_{len(self.stability_reports) + 1:04d}"
        
        # Aggregate metrics
        duplicate_count = len(self.duplicate_clusters)
        duplicate_growth = (
            sum(c.growth_rate for c in self.duplicate_clusters)
            / len(self.duplicate_clusters)
            if self.duplicate_clusters
            else 0.0
        )
        
        dilution_trend = (
            sum(m.dilution_vs_baseline for m in self.context_dilution_metrics)
            / len(self.context_dilution_metrics)
            if self.context_dilution_metrics
            else 0.0
        )
        
        volatility_avg = (
            sum(m.ranking_consistency_score for m in self.ranking_volatility_metrics)
            / len(self.ranking_volatility_metrics)
            if self.ranking_volatility_metrics
            else 1.0
        )
        
        embedding_drift_count = len(self.embedding_drift_events)
        drift_severity_avg = (
            sum(
                {"low": 0.3, "medium": 0.6, "high": 0.9}.get(e.severity, 0.5)
                for e in self.embedding_drift_events
            )
            / len(self.embedding_drift_events)
            if self.embedding_drift_events
            else 0.0
        )
        
        # Calculate health score
        health_score = (
            (1.0 - min(duplicate_growth / 10, 1.0)) * 0.25
            + (1.0 - max(min(dilution_trend / 10, 1.0), 0.0)) * 0.25
            + volatility_avg * 0.25
            + (1.0 - drift_severity_avg) * 0.25
        ) * 100
        
        # Determine health status
        if health_score > 80:
            health_status = "healthy"
        elif health_score > 50:
            health_status = "degrading"
        else:
            health_status = "critical"
        
        # Identify critical issues
        critical_issues = []
        warning_issues = []
        recommendations = []
        
        if duplicate_growth > 2:
            critical_issues.append(
                f"High duplicate growth rate: {duplicate_growth:.1f} clusters/day"
            )
            recommendations.append("Run duplicate deduplication")
        
        if dilution_trend > 5:
            warning_issues.append("Context dilution trend detected")
            recommendations.append("Review chunk relevance scoring")
        
        if volatility_avg < 0.7:
            warning_issues.append("Ranking volatility detected")
            recommendations.append("Stabilize ranking algorithm")
        
        if embedding_drift_count > 2:
            critical_issues.append(f"Multiple embedding drift events: {embedding_drift_count}")
            recommendations.append("Re-index embeddings")
        
        urgency = (
            "critical" if len(critical_issues) > 2
            else "high" if len(critical_issues) > 0
            else "medium" if len(warning_issues) > 0
            else "low"
        )
        
        report = StabilityReport(
            report_id=report_id,
            report_date=datetime.now().isoformat(),
            measurement_period=measurement_period,
            health_status=health_status,
            health_score=health_score,
            duplicate_cluster_count=duplicate_count,
            duplicate_growth_rate=duplicate_growth,
            context_dilution_trend=dilution_trend,
            ranking_volatility_avg=1.0 - volatility_avg,
            embedding_drift_count=embedding_drift_count,
            embedding_drift_severity_avg=drift_severity_avg,
            critical_issues=critical_issues,
            warning_issues=warning_issues,
            recommendations=recommendations,
            urgency=urgency,
        )
        
        self.stability_reports.append(report)
        return report
    
    # Helper methods
    def _calculate_vector_distance(self, vec1: list, vec2: list) -> float:
        """Calculate Euclidean distance between vectors."""
        if not vec1 or not vec2:
            return 0.0
        
        if len(vec1) != len(vec2):
            return 1.0  # Maximum distance if dimensions don't match
        
        sum_sq_diff = sum((a - b) ** 2 for a, b in zip(vec1, vec2))
        return (sum_sq_diff ** 0.5) / (len(vec1) ** 0.5)  # Normalize
    
    def export_stability_data(self, output_file: Path) -> None:
        """Export all stability data to JSON."""
        export_data = {
            "duplicate_clusters": [asdict(c) for c in self.duplicate_clusters],
            "context_dilution_metrics": [
                asdict(m) for m in self.context_dilution_metrics
            ],
            "ranking_volatility_metrics": [
                asdict(m) for m in self.ranking_volatility_metrics
            ],
            "embedding_drift_events": [asdict(e) for e in self.embedding_drift_events],
            "stability_reports": [asdict(r) for r in self.stability_reports],
            "export_time": datetime.now().isoformat(),
        }
        
        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2)
    
    def get_stability_summary(self) -> dict:
        """Get overall stability summary."""
        
        latest_report = (
            self.stability_reports[-1] if self.stability_reports else None
        )
        
        return {
            "total_duplicate_clusters": len(self.duplicate_clusters),
            "total_dilution_measurements": len(self.context_dilution_metrics),
            "total_volatility_measurements": len(self.ranking_volatility_metrics),
            "total_drift_events": len(self.embedding_drift_events),
            "latest_health_status": (
                latest_report.health_status if latest_report else "unknown"
            ),
            "latest_health_score": (
                latest_report.health_score if latest_report else 0
            ),
            "critical_issues_count": (
                len(latest_report.critical_issues) if latest_report else 0
            ),
        }


if __name__ == "__main__":
    # Demo
    analyzer = RetrievalStabilityAnalyzer()
    
    # Detect duplicate cluster
    analyzer.detect_duplicate_cluster([
        {"id": "doc1", "content": "Text A", "hash": "hash1"},
        {"id": "doc2", "content": "Text A duplicate", "hash": "hash1"},
        {"id": "doc3", "content": "Text A variation", "hash": "hash1_var"},
    ])
    
    # Measure context dilution
    analyzer.measure_context_dilution([
        {"id": "chunk1", "content": "text", "relevance_score": 0.9},
        {"id": "chunk2", "content": "text", "relevance_score": 0.75},
        {"id": "chunk3", "content": "text", "relevance_score": 0.2},
    ])
    
    # Measure ranking volatility
    analyzer.measure_ranking_volatility(
        query_id="q1",
        ranking_snapshots=[
            ["doc1", "doc2", "doc3", "doc4", "doc5"],
            ["doc1", "doc3", "doc2", "doc5", "doc4"],
        ],
    )
    
    # Detect embedding drift
    analyzer.detect_embedding_drift([
        {"doc_id": "doc1", "old_vector": [0.1, 0.2], "new_vector": [0.15, 0.25]},
        {"doc_id": "doc2", "old_vector": [0.3, 0.4], "new_vector": [0.4, 0.5]},
    ])
    
    # Generate report
    analyzer.generate_stability_report()
    
    # Print summary
    summary = analyzer.get_stability_summary()
    print(json.dumps(summary, indent=2))
