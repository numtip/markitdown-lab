#!/usr/bin/env python3
"""
Human Review Workflow

Enables:
- Chunk approval/rejection
- Sensitive data flagging
- OCR quality assessment
- Duplicate merge coordination
- Review progress tracking
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class ReviewStatus(str, Enum):
    """Review status for chunks."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FLAGGED = "flagged"
    NEEDS_REVISION = "needs_revision"


class FlagType(str, Enum):
    """Types of flags."""
    SENSITIVE_DATA = "sensitive_data"
    OCR_QUALITY = "ocr_quality"
    TRUNCATION = "truncation"
    ENCODING = "encoding"
    DUPLICATE = "duplicate"
    UNCLEAR_BOUNDARY = "unclear_boundary"


@dataclass
class ChunkReview:
    """Review metadata for a chunk."""
    chunk_id: int
    status: ReviewStatus = ReviewStatus.PENDING
    reviewer_notes: str = ""
    flags: list[FlagType] = field(default_factory=list)
    approval_timestamp: str | None = None
    reviewer_id: str | None = None
    merge_with_chunk_id: int | None = None
    ocr_confidence: float | None = None
    
    def mark_approved(self, reviewer_id: str, notes: str = "") -> None:
        """Mark chunk as approved."""
        self.status = ReviewStatus.APPROVED
        self.reviewer_id = reviewer_id
        self.reviewer_notes = notes
        self.approval_timestamp = datetime.now().isoformat()
    
    def mark_rejected(self, reviewer_id: str, reason: str) -> None:
        """Mark chunk as rejected."""
        self.status = ReviewStatus.REJECTED
        self.reviewer_id = reviewer_id
        self.reviewer_notes = reason
        self.approval_timestamp = datetime.now().isoformat()
    
    def add_flag(self, flag_type: FlagType) -> None:
        """Add a flag to chunk."""
        if flag_type not in self.flags:
            self.flags.append(flag_type)
            self.status = ReviewStatus.FLAGGED
    
    def has_sensitive_data(self) -> bool:
        """Check if flagged as sensitive."""
        return FlagType.SENSITIVE_DATA in self.flags


@dataclass
class ReviewQueue:
    """Queue of chunks requiring review."""
    pending_count: int = 0
    flagged_count: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    total_reviewed: int = 0
    
    @property
    def completion_percentage(self) -> float:
        total = self.pending_count + self.total_reviewed
        return (self.total_reviewed / total * 100) if total > 0 else 0.0
    
    @property
    def flag_percentage(self) -> float:
        reviewed = self.flagged_count + self.approved_count + self.rejected_count
        return (self.flagged_count / reviewed * 100) if reviewed > 0 else 0.0


class HumanReviewWorkflow:
    """Manages human review process for chunks."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_review_table()
    
    def close(self) -> None:
        self.conn.close()
    
    def _init_review_table(self) -> None:
        """Initialize review table if needed."""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS chunk_reviews (
                chunk_id INTEGER PRIMARY KEY,
                status TEXT DEFAULT 'pending',
                reviewer_notes TEXT,
                flags TEXT,
                approval_timestamp TEXT,
                reviewer_id TEXT,
                merge_with_chunk_id INTEGER,
                ocr_confidence REAL
            )
        """)
        self.conn.commit()
    
    def get_next_for_review(self) -> ChunkReview | None:
        """Get next chunk pending review."""
        cur = self.conn.execute(
            "SELECT * FROM chunk_reviews WHERE status = 'pending' LIMIT 1"
        )
        row = cur.fetchone()
        
        if row:
            return self._row_to_review(row)
        return None
    
    def get_flagged_chunks(self, flag_type: FlagType | None = None) -> list[ChunkReview]:
        """Get all flagged chunks."""
        query = "SELECT * FROM chunk_reviews WHERE status = 'flagged'"
        
        if flag_type:
            query += f" AND flags LIKE '%{flag_type.value}%'"
        
        cur = self.conn.execute(query + " ORDER BY chunk_id")
        return [self._row_to_review(row) for row in cur.fetchall()]
    
    def get_sensitive_chunks(self) -> list[ChunkReview]:
        """Get chunks flagged as sensitive."""
        return self.get_flagged_chunks(FlagType.SENSITIVE_DATA)
    
    def get_ocr_quality_issues(self) -> list[ChunkReview]:
        """Get chunks with OCR quality concerns."""
        return self.get_flagged_chunks(FlagType.OCR_QUALITY)
    
    def approve_chunk(
        self,
        chunk_id: int,
        reviewer_id: str,
        notes: str = "",
    ) -> None:
        """Approve a chunk."""
        self.conn.execute(
            """
            UPDATE chunk_reviews
            SET status = ?, reviewer_id = ?, reviewer_notes = ?, approval_timestamp = ?
            WHERE chunk_id = ?
            """,
            (ReviewStatus.APPROVED.value, reviewer_id, notes, datetime.now().isoformat(), chunk_id)
        )
        self.conn.commit()
    
    def reject_chunk(
        self,
        chunk_id: int,
        reviewer_id: str,
        reason: str,
    ) -> None:
        """Reject a chunk."""
        self.conn.execute(
            """
            UPDATE chunk_reviews
            SET status = ?, reviewer_id = ?, reviewer_notes = ?, approval_timestamp = ?
            WHERE chunk_id = ?
            """,
            (ReviewStatus.REJECTED.value, reviewer_id, reason, datetime.now().isoformat(), chunk_id)
        )
        self.conn.commit()
    
    def flag_chunk(
        self,
        chunk_id: int,
        flag_type: FlagType,
        reviewer_id: str = "system",
    ) -> None:
        """Flag chunk with specific issue."""
        cur = self.conn.execute(
            "SELECT flags FROM chunk_reviews WHERE chunk_id = ?",
            (chunk_id,)
        )
        row = cur.fetchone()
        
        flags = []
        if row and row[0]:
            flags = json.loads(row[0])
        
        if flag_type.value not in flags:
            flags.append(flag_type.value)
        
        self.conn.execute(
            """
            UPDATE chunk_reviews
            SET status = ?, flags = ?, reviewer_id = ?
            WHERE chunk_id = ?
            """,
            (ReviewStatus.FLAGGED.value, json.dumps(flags), reviewer_id, chunk_id)
        )
        self.conn.commit()
    
    def mark_for_merge(
        self,
        chunk_id: int,
        merge_with_id: int,
        reviewer_id: str = "system",
    ) -> None:
        """Mark chunk to be merged with another."""
        self.conn.execute(
            """
            UPDATE chunk_reviews
            SET merge_with_chunk_id = ?, status = ?, reviewer_id = ?
            WHERE chunk_id = ?
            """,
            (merge_with_id, ReviewStatus.NEEDS_REVISION.value, reviewer_id, chunk_id)
        )
        self.conn.commit()
    
    def set_ocr_confidence(
        self,
        chunk_id: int,
        confidence: float,
    ) -> None:
        """Set OCR confidence score for chunk."""
        self.conn.execute(
            "UPDATE chunk_reviews SET ocr_confidence = ? WHERE chunk_id = ?",
            (confidence, chunk_id)
        )
        self.conn.commit()
    
    def get_review_queue_status(self) -> ReviewQueue:
        """Get current review queue status."""
        queue = ReviewQueue()
        
        # Count statuses
        statuses = {
            ReviewStatus.PENDING.value: "pending_count",
            ReviewStatus.FLAGGED.value: "flagged_count",
            ReviewStatus.APPROVED.value: "approved_count",
            ReviewStatus.REJECTED.value: "rejected_count",
        }
        
        for status_value, attr in statuses.items():
            cur = self.conn.execute(
                "SELECT COUNT(*) as cnt FROM chunk_reviews WHERE status = ?",
                (status_value,)
            )
            row = cur.fetchone()
            setattr(queue, attr, row[0] if row else 0)
        
        queue.total_reviewed = queue.flagged_count + queue.approved_count + queue.rejected_count
        
        return queue
    
    def get_review_statistics(self) -> dict[str, Any]:
        """Get comprehensive review statistics."""
        queue = self.get_review_queue_status()
        
        # OCR confidence stats
        cur = self.conn.execute(
            "SELECT AVG(ocr_confidence), MIN(ocr_confidence), MAX(ocr_confidence) FROM chunk_reviews WHERE ocr_confidence IS NOT NULL"
        )
        row = cur.fetchone()
        ocr_avg = row[0] or 0
        ocr_min = row[1] or 0
        ocr_max = row[2] or 0
        
        # Reviewer stats
        cur = self.conn.execute(
            "SELECT reviewer_id, COUNT(*) as cnt FROM chunk_reviews WHERE reviewer_id IS NOT NULL GROUP BY reviewer_id"
        )
        reviewer_stats = {row[0]: row[1] for row in cur.fetchall()}
        
        # Most common flags
        cur = self.conn.execute(
            "SELECT flags FROM chunk_reviews WHERE flags IS NOT NULL"
        )
        flag_counts = {}
        for row in cur.fetchall():
            if row[0]:
                flags = json.loads(row[0])
                for flag in flags:
                    flag_counts[flag] = flag_counts.get(flag, 0) + 1
        
        return {
            "review_queue": asdict(queue),
            "completion_percentage": queue.completion_percentage,
            "flag_percentage": queue.flag_percentage,
            "ocr_confidence": {
                "average": ocr_avg,
                "min": ocr_min,
                "max": ocr_max,
                "samples": queue.approved_count + queue.flagged_count,
            },
            "reviewer_activity": reviewer_stats,
            "flag_distribution": flag_counts,
        }
    
    def export_review_report(self, output_path: Path) -> None:
        """Export comprehensive review report."""
        stats = self.get_review_statistics()
        
        report_lines = [
            "# Human Review Workflow Report",
            "",
            "## Queue Status",
            f"- Pending: {stats['review_queue']['pending_count']}",
            f"- Flagged: {stats['review_queue']['flagged_count']}",
            f"- Approved: {stats['review_queue']['approved_count']}",
            f"- Rejected: {stats['review_queue']['rejected_count']}",
            f"- Completion: {stats['completion_percentage']:.1f}%",
            "",
            "## OCR Quality",
            f"- Average confidence: {stats['ocr_confidence']['average']:.2f}",
            f"- Range: {stats['ocr_confidence']['min']:.2f} - {stats['ocr_confidence']['max']:.2f}",
            f"- Assessed chunks: {stats['ocr_confidence']['samples']}",
            "",
            "## Reviewer Activity",
        ]
        
        for reviewer, count in stats['reviewer_activity'].items():
            report_lines.append(f"- {reviewer}: {count} chunks")
        
        if stats['flag_distribution']:
            report_lines.extend(["", "## Flag Distribution"])
            for flag, count in sorted(stats['flag_distribution'].items(), key=lambda x: x[1], reverse=True):
                report_lines.append(f"- {flag}: {count}")
        
        output_path.write_text("\n".join(report_lines))
    
    def _row_to_review(self, row: sqlite3.Row) -> ChunkReview:
        """Convert database row to ChunkReview."""
        flags = []
        if row["flags"]:
            flags = json.loads(row["flags"])
        
        return ChunkReview(
            chunk_id=row["chunk_id"],
            status=ReviewStatus(row["status"]),
            reviewer_notes=row["reviewer_notes"] or "",
            flags=[FlagType(f) for f in flags],
            approval_timestamp=row["approval_timestamp"],
            reviewer_id=row["reviewer_id"],
            merge_with_chunk_id=row["merge_with_chunk_id"],
            ocr_confidence=row["ocr_confidence"],
        )


class BatchReviewProcessor:
    """Process chunks in batches for review."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def close(self) -> None:
        self.conn.close()
    
    def auto_flag_sensitive_data(self, chunk_id: int) -> bool:
        """Auto-detect and flag chunks with sensitive data."""
        cur = self.conn.execute(
            "SELECT text FROM chunks WHERE id = ?",
            (chunk_id,)
        )
        row = cur.fetchone()
        
        if not row:
            return False
        
        text = row["text"]
        
        # Pattern detection
        sensitive_patterns = [
            r"password[:=]",
            r"api[_-]?key[:=]",
            r"secret[:=]",
            r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",  # IP addresses
            r"[a-z0-9]{32}",  # Hashes/tokens
        ]
        
        import re
        for pattern in sensitive_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
    
    def assess_ocr_quality(self, chunk_id: int) -> float:
        """Assess OCR quality based on text characteristics."""
        cur = self.conn.execute(
            "SELECT text FROM chunks WHERE id = ?",
            (chunk_id,)
        )
        row = cur.fetchone()
        
        if not row:
            return 0.0
        
        text = row["text"]
        score = 1.0
        
        # Check for common OCR errors
        ocr_indicators = [
            ("l" in text and "1" in text, 0.05),  # Possible l/1 confusion
            ("O" in text and "0" in text, 0.05),  # Possible O/0 confusion
            ("|" in text, 0.05),  # Pipe character (rare in normal text)
        ]
        
        for condition, penalty in ocr_indicators:
            if condition:
                score -= penalty
        
        # Reward well-formed text
        if len(text) > 100 and "\n" in text:
            score += 0.1
        
        return max(0.0, min(1.0, score))
