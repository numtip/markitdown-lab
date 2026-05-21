#!/usr/bin/env python3
"""
Ingestion Analytics Module

Tracks:
- File type statistics
- Chunk growth metrics
- Duplicate ratios
- Failed-file trends
- Processing performance
"""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from datetime import datetime, timezone


@dataclass
class FileTypeStats:
    """Statistics for a file type."""
    extension: str
    count: int = 0
    total_bytes: int = 0
    total_chunks: int = 0
    success_count: int = 0
    fail_count: int = 0
    duplicate_count: int = 0
    avg_chunks_per_file: float = 0.0
    avg_file_size: float = 0.0
    
    @property
    def success_rate(self) -> float:
        total = self.success_count + self.fail_count
        return (self.success_count / total * 100) if total > 0 else 0.0


@dataclass
class ChunkGrowthMetrics:
    """Chunk growth and distribution metrics."""
    total_chunks: int = 0
    unique_chunks: int = 0
    duplicate_chunks: int = 0
    total_tokens: int = 0
    avg_chunk_size: float = 0.0
    median_chunk_size: float = 0.0
    min_chunk_size: int = 0
    max_chunk_size: int = 0
    embedded_chunk_count: int = 0
    embedding_coverage: float = 0.0


@dataclass
class FailureAnalysis:
    """Analysis of failed file processing."""
    total_failed: int = 0
    failed_by_extension: dict[str, int] = field(default_factory=dict)
    failed_by_reason: dict[str, int] = field(default_factory=dict)
    recent_failures: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class IngestionAnalytics:
    """Complete ingestion analytics."""
    report_time: str
    db_path: Path
    
    total_files: int = 0
    total_bytes: int = 0
    processing_time_seconds: float = 0.0
    
    file_type_stats: dict[str, FileTypeStats] = field(default_factory=dict)
    chunk_metrics: ChunkGrowthMetrics = field(default_factory=ChunkGrowthMetrics)
    failures: FailureAnalysis = field(default_factory=FailureAnalysis)
    
    # Quality metrics
    duplicate_ratio: float = 0.0
    embedded_ratio: float = 0.0
    
    # Trends (from multiple runs)
    growth_trend: list[dict[str, Any]] = field(default_factory=list)


class IngestionAnalyzer:
    """Analyzes ingestion results from SQLite database."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def close(self) -> None:
        self.conn.close()
    
    def analyze_current_state(
        self,
        include_trend_history: bool = False,
    ) -> IngestionAnalytics:
        """Analyze current database state."""
        
        analytics = IngestionAnalytics(
            report_time=self._get_timestamp(),
            db_path=self.db_path,
        )
        
        # File statistics
        analytics.file_type_stats = self._analyze_file_types()
        analytics.total_files = sum(s.count for s in analytics.file_type_stats.values())
        analytics.total_bytes = sum(s.total_bytes for s in analytics.file_type_stats.values())
        
        # Chunk metrics
        analytics.chunk_metrics = self._analyze_chunks()
        
        # Failure analysis
        analytics.failures = self._analyze_failures()
        
        # Quality ratios
        total_chunks = analytics.chunk_metrics.total_chunks
        analytics.duplicate_ratio = (
            analytics.chunk_metrics.duplicate_chunks / total_chunks * 100
            if total_chunks > 0 else 0.0
        )
        analytics.embedded_ratio = (
            analytics.chunk_metrics.embedded_chunk_count / total_chunks * 100
            if total_chunks > 0 else 0.0
        )
        
        return analytics
    
    def _analyze_file_types(self) -> dict[str, FileTypeStats]:
        """Analyze statistics by file extension."""
        
        stats: dict[str, FileTypeStats] = {}
        
        # Query files grouped by extension
        cur = self.conn.execute("""
            SELECT
                extension,
                COUNT(*) as count,
                SUM(size_bytes) as total_bytes,
                SUM(chunk_count) as total_chunks,
                SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success_count,
                SUM(CASE WHEN status != 'success' THEN 1 ELSE 0 END) as fail_count,
                SUM(CASE WHEN is_duplicate = 1 THEN 1 ELSE 0 END) as duplicate_count
            FROM files
            GROUP BY extension
        """)
        
        for row in cur.fetchall():
            ext = row["extension"] or "unknown"
            count = row["count"] or 0
            total_bytes = row["total_bytes"] or 0
            total_chunks = row["total_chunks"] or 0
            success = row["success_count"] or 0
            fails = row["fail_count"] or 0
            dupes = row["duplicate_count"] or 0
            
            stat = FileTypeStats(
                extension=ext,
                count=count,
                total_bytes=total_bytes,
                total_chunks=total_chunks,
                success_count=success,
                fail_count=fails,
                duplicate_count=dupes,
                avg_chunks_per_file=(total_chunks / count) if count > 0 else 0.0,
                avg_file_size=(total_bytes / count) if count > 0 else 0.0,
            )
            stats[ext] = stat
        
        return stats
    
    def _analyze_chunks(self) -> ChunkGrowthMetrics:
        """Analyze chunk distribution and growth."""
        
        metrics = ChunkGrowthMetrics()
        
        # Get chunk statistics
        cur = self.conn.execute("""
            SELECT
                COUNT(*) as total,
                COUNT(DISTINCT id) as unique_count,
                SUM(CASE WHEN char_length > 0 THEN 1 ELSE 0 END) as non_empty,
                AVG(char_length) as avg_size,
                MIN(char_length) as min_size,
                MAX(char_length) as max_size
            FROM chunks
        """)
        
        row = cur.fetchone()
        if row:
            metrics.total_chunks = row["total"] or 0
            metrics.unique_chunks = row["unique_count"] or 0
            metrics.avg_chunk_size = float(row["avg_size"] or 0.0)
            metrics.min_chunk_size = row["min_size"] or 0
            metrics.max_chunk_size = row["max_size"] or 0
        
        # Get duplicate chunks (from duplicate_relationships table)
        try:
            cur = self.conn.execute("SELECT COUNT(*) as dup_count FROM duplicate_relationships")
            row = cur.fetchone()
            metrics.duplicate_chunks = row["dup_count"] or 0 if row else 0
        except sqlite3.OperationalError:
            metrics.duplicate_chunks = 0
        
        # Get embedding statistics
        cur = self.conn.execute("""
            SELECT
                COUNT(*) as embedded_count
            FROM embeddings
            WHERE vector_blob IS NOT NULL
        """)
        row = cur.fetchone()
        metrics.embedded_chunk_count = row["embedded_count"] or 0 if row else 0
        metrics.embedding_coverage = (
            metrics.embedded_chunk_count / metrics.total_chunks * 100
            if metrics.total_chunks > 0 else 0.0
        )
        
        # Estimate total tokens (rough: 1 token ~= 4 chars)
        metrics.total_tokens = int(metrics.avg_chunk_size * metrics.total_chunks / 4)
        
        # Median chunk size
        cur = self.conn.execute("""
            SELECT char_length FROM chunks
            ORDER BY char_length
            LIMIT 1 OFFSET (
                SELECT COUNT(*) / 2 FROM chunks
            )
        """)
        row = cur.fetchone()
        metrics.median_chunk_size = row["char_length"] or 0 if row else 0
        
        return metrics
    
    def _analyze_failures(self) -> FailureAnalysis:
        """Analyze failed file processing."""
        
        analysis = FailureAnalysis()
        
        # Count failed files
        cur = self.conn.execute("""
            SELECT COUNT(*) as failed_count FROM files WHERE status != 'success'
        """)
        row = cur.fetchone()
        analysis.total_failed = row["failed_count"] or 0 if row else 0
        
        # Failed by extension
        cur = self.conn.execute("""
            SELECT
                extension,
                COUNT(*) as count
            FROM files
            WHERE status != 'success'
            GROUP BY extension
        """)
        for row in cur.fetchall():
            ext = row["extension"] or "unknown"
            analysis.failed_by_extension[ext] = row["count"] or 0
        
        # Failed by reason (from notes field)
        cur = self.conn.execute("""
            SELECT
                SUBSTR(notes, 1, 50) as reason,
                COUNT(*) as count
            FROM files
            WHERE status != 'success' AND notes IS NOT NULL
            GROUP BY reason
        """)
        for row in cur.fetchall():
            reason = row["reason"] or "unknown"
            analysis.failed_by_reason[reason] = row["count"] or 0
        
        # Recent failures (last 10)
        cur = self.conn.execute("""
            SELECT
                filename,
                extension,
                status,
                notes
            FROM files
            WHERE status != 'success'
            ORDER BY file_id DESC
            LIMIT 10
        """)
        analysis.recent_failures = [
            {
                "filename": row["filename"],
                "extension": row["extension"],
                "status": row["status"],
                "reason": row["notes"],
            }
            for row in cur.fetchall()
        ]
        
        return analysis
    
    def generate_report(self, analytics: IngestionAnalytics) -> str:
        """Generate human-readable text report."""
        
        lines = [
            "# Ingestion Analytics Report",
            f"\n**Generated**: {analytics.report_time}",
            f"**Database**: {analytics.db_path}",
            "",
            "## Summary",
            f"- Total Files: {analytics.total_files}",
            f"- Total Size: {self._format_bytes(analytics.total_bytes)}",
            f"- Total Chunks: {analytics.chunk_metrics.total_chunks}",
            f"- Unique Chunks: {analytics.chunk_metrics.unique_chunks}",
            f"- Duplicate Ratio: {analytics.duplicate_ratio:.1f}%",
            f"- Embedded Coverage: {analytics.embedded_ratio:.1f}%",
            "",
            "## File Type Statistics",
        ]
        
        # File type table
        lines.extend([
            "",
            "| Extension | Count | Total Size | Chunks | Success Rate |",
            "|-----------|-------|-----------|--------|--------------|",
        ])
        for ext, stat in sorted(analytics.file_type_stats.items()):
            lines.append(
                f"| {ext} | {stat.count} | {self._format_bytes(stat.total_bytes)} | "
                f"{stat.total_chunks} | {stat.success_rate:.1f}% |"
            )
        
        lines.extend([
            "",
            "## Chunk Metrics",
            f"- Average Chunk Size: {analytics.chunk_metrics.avg_chunk_size:.0f} chars",
            f"- Median Chunk Size: {analytics.chunk_metrics.median_chunk_size:.0f} chars",
            f"- Min/Max: {analytics.chunk_metrics.min_chunk_size} / {analytics.chunk_metrics.max_chunk_size}",
            f"- Estimated Total Tokens: {analytics.chunk_metrics.total_tokens:,}",
            "",
            "## Failure Analysis",
            f"- Total Failed Files: {analytics.failures.total_failed}",
        ])
        
        if analytics.failures.failed_by_extension:
            lines.append("- Failed by Extension:")
            for ext, count in sorted(analytics.failures.failed_by_extension.items()):
                lines.append(f"  - {ext}: {count}")
        
        if analytics.failures.recent_failures:
            lines.extend([
                "- Recent Failures (last 10):",
            ])
            for failure in analytics.failures.recent_failures:
                lines.append(
                    f"  - {failure['filename']}: {failure['reason'][:50]}"
                )
        
        return "\n".join(lines)
    
    def export_analytics(self, analytics: IngestionAnalytics, output_path: Path) -> None:
        """Export analytics to JSON."""
        
        data = {
            "report_time": analytics.report_time,
            "summary": {
                "total_files": analytics.total_files,
                "total_bytes": analytics.total_bytes,
                "total_chunks": analytics.chunk_metrics.total_chunks,
                "duplicate_ratio_pct": analytics.duplicate_ratio,
                "embedded_ratio_pct": analytics.embedded_ratio,
            },
            "file_type_stats": {
                ext: {
                    "count": stat.count,
                    "total_bytes": stat.total_bytes,
                    "total_chunks": stat.total_chunks,
                    "success_rate_pct": stat.success_rate,
                    "avg_chunks_per_file": stat.avg_chunks_per_file,
                }
                for ext, stat in analytics.file_type_stats.items()
            },
            "chunk_metrics": {
                "total_chunks": analytics.chunk_metrics.total_chunks,
                "unique_chunks": analytics.chunk_metrics.unique_chunks,
                "duplicate_chunks": analytics.chunk_metrics.duplicate_chunks,
                "avg_chunk_size": analytics.chunk_metrics.avg_chunk_size,
                "median_chunk_size": analytics.chunk_metrics.median_chunk_size,
                "embedded_count": analytics.chunk_metrics.embedded_chunk_count,
                "embedding_coverage_pct": analytics.chunk_metrics.embedding_coverage,
            },
            "failures": {
                "total_failed": analytics.failures.total_failed,
                "failed_by_extension": analytics.failures.failed_by_extension,
                "recent_failures": analytics.failures.recent_failures[:5],
            },
        }
        
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
    
    def _format_bytes(self, num_bytes: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ["B", "KB", "MB", "GB"]:
            if num_bytes < 1024:
                return f"{num_bytes:.1f} {unit}"
            num_bytes /= 1024
        return f"{num_bytes:.1f} TB"
    
    def _get_timestamp(self) -> str:
        """Get ISO timestamp."""
        return datetime.now(timezone.utc).isoformat()
