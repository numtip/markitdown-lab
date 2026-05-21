#!/usr/bin/env python3
"""
Operator Review Simulation

Real-world operator review workflow with:
- Approval/rejection simulation
- False positive tracking
- Reviewer disagreement metrics
- Review latency analytics
"""

from __future__ import annotations

import json
import random
import sqlite3
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path


class ApprovalDecision(Enum):
    """Operator decision on chunk."""
    APPROVE = "approve"
    REJECT = "reject"
    FLAG = "flag"
    REQUEST_REVISION = "request_revision"


@dataclass
class ReviewerProfile:
    """Simulated reviewer characteristics."""
    reviewer_id: str
    experience_level: str  # "novice", "intermediate", "expert"
    approval_bias: float  # 0-1, higher = more approvals
    speed_ms: float  # avg review time
    accuracy: float  # 0-1, likelihood of correct decision
    false_positive_rate: float  # tendency to flag false positives
    false_negative_rate: float  # tendency to miss issues


@dataclass
class ReviewRecord:
    """Single review record."""
    review_id: str
    chunk_id: int
    reviewer_id: str
    decision: str  # approve/reject/flag
    confidence: float  # reviewer confidence 0-1
    latency_ms: float  # time to review
    notes: str
    timestamp: str
    is_correct: bool  # if known ground truth
    false_positive: bool  # flagged but no issue
    false_negative: bool  # missed an issue


@dataclass
class ReviewerStats:
    """Aggregated reviewer statistics."""
    reviewer_id: str
    total_reviews: int = 0
    approval_rate: float = 0.0
    rejection_rate: float = 0.0
    avg_confidence: float = 0.0
    avg_latency_ms: float = 0.0
    accuracy: float = 0.0
    false_positive_count: int = 0
    false_negative_count: int = 0
    agreement_with_others: float = 0.0


class OperatorReviewSimulator:
    """Simulates real-world operator reviews."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self._init_review_tables()
        self.reviewers: dict[str, ReviewerProfile] = {}
        self.review_history: list[ReviewRecord] = []
    
    def _init_review_tables(self) -> None:
        """Initialize review tracking tables."""
        
        cursor = self.conn.cursor()
        
        # Reviewer profiles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reviewer_profiles (
                reviewer_id TEXT PRIMARY KEY,
                experience_level TEXT,
                approval_bias REAL,
                speed_ms REAL,
                accuracy REAL,
                false_positive_rate REAL,
                false_negative_rate REAL
            )
        """)
        
        # Review records table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS review_records (
                review_id TEXT PRIMARY KEY,
                chunk_id INTEGER,
                reviewer_id TEXT,
                decision TEXT,
                confidence REAL,
                latency_ms REAL,
                notes TEXT,
                timestamp TEXT,
                is_correct INTEGER,
                false_positive INTEGER,
                false_negative INTEGER,
                FOREIGN KEY (reviewer_id) REFERENCES reviewer_profiles(reviewer_id)
            )
        """)
        
        self.conn.commit()
    
    def register_reviewer(self, profile: ReviewerProfile) -> None:
        """Register a reviewer profile."""
        
        self.reviewers[profile.reviewer_id] = profile
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO reviewer_profiles VALUES
            (?, ?, ?, ?, ?, ?, ?)
        """, (
            profile.reviewer_id,
            profile.experience_level,
            profile.approval_bias,
            profile.speed_ms,
            profile.accuracy,
            profile.false_positive_rate,
            profile.false_negative_rate,
        ))
        
        self.conn.commit()
    
    def simulate_review(
        self,
        chunk_id: int,
        reviewer_id: str,
        chunk_text: str = "",
        ground_truth_has_issue: bool = False,
    ) -> ReviewRecord:
        """Simulate single chunk review."""
        
        if reviewer_id not in self.reviewers:
            raise ValueError(f"Unknown reviewer: {reviewer_id}")
        
        reviewer = self.reviewers[reviewer_id]
        review_id = f"review_{int(time.time() * 1000)}_{chunk_id}"
        
        # Simulate review latency (normal distribution around avg)
        latency = max(100, random.gauss(reviewer.speed_ms, reviewer.speed_ms * 0.2))
        
        # Simulate confidence (higher for experts)
        base_confidence = 0.5 + (0.5 * (1.0 if reviewer.experience_level == "expert" else 0.5))
        confidence = max(0.3, min(0.99, random.gauss(base_confidence, 0.15)))
        
        # Determine decision based on:
        # 1. Ground truth (if has issue)
        # 2. Reviewer accuracy
        # 3. Reviewer bias
        
        decision = self._determine_decision(
            reviewer=reviewer,
            has_issue=ground_truth_has_issue,
            confidence=confidence,
        )
        
        # Track correctness
        is_correct = (
            (decision == ApprovalDecision.APPROVE and not ground_truth_has_issue) or
            (decision != ApprovalDecision.APPROVE and ground_truth_has_issue)
        )
        
        # Track false positives/negatives
        false_positive = (decision != ApprovalDecision.APPROVE and not ground_truth_has_issue)
        false_negative = (decision == ApprovalDecision.APPROVE and ground_truth_has_issue)
        
        record = ReviewRecord(
            review_id=review_id,
            chunk_id=chunk_id,
            reviewer_id=reviewer_id,
            decision=decision.value,
            confidence=confidence,
            latency_ms=latency,
            notes=self._generate_notes(decision, chunk_text[:100]),
            timestamp=datetime.now().isoformat(),
            is_correct=is_correct,
            false_positive=false_positive,
            false_negative=false_negative,
        )
        
        self.review_history.append(record)
        self._save_review(record)
        
        return record
    
    def _determine_decision(
        self,
        reviewer: ReviewerProfile,
        has_issue: bool,
        confidence: float,
    ) -> ApprovalDecision:
        """Determine reviewer decision."""
        
        # Base decision on accuracy and bias
        rand = random.random()
        
        if has_issue:
            # Reviewer has issue to detect
            if rand < reviewer.accuracy:
                # Correctly identifies issue
                decision = random.choice([
                    ApprovalDecision.FLAG,
                    ApprovalDecision.REJECT,
                ])
            else:
                # Misses issue (false negative)
                decision = ApprovalDecision.APPROVE
        else:
            # No issue present
            if rand < reviewer.approval_bias:
                decision = ApprovalDecision.APPROVE
            else:
                # May flag unnecessarily (false positive)
                if rand < reviewer.false_positive_rate:
                    decision = ApprovalDecision.FLAG
                else:
                    decision = ApprovalDecision.APPROVE
        
        return decision
    
    def _generate_notes(self, decision: ApprovalDecision, text_preview: str) -> str:
        """Generate reviewer notes."""
        
        templates = {
            ApprovalDecision.APPROVE: [
                "Content looks good",
                "Passes quality check",
                "Ready for index",
            ],
            ApprovalDecision.REJECT: [
                "Content corrupted",
                "Encoding issues",
                "Unsafe content",
            ],
            ApprovalDecision.FLAG: [
                "Needs manual review",
                "Potential issue detected",
                "Requires attention",
            ],
            ApprovalDecision.REQUEST_REVISION: [
                "Please clean up formatting",
                "Needs boundary adjustment",
                "Requires sanitization",
            ],
        }
        
        return random.choice(templates.get(decision, ["Reviewed"]))
    
    def _save_review(self, record: ReviewRecord) -> None:
        """Save review to database."""
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO review_records VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record.review_id,
            record.chunk_id,
            record.reviewer_id,
            record.decision,
            record.confidence,
            record.latency_ms,
            record.notes,
            record.timestamp,
            1 if record.is_correct else 0,
            1 if record.false_positive else 0,
            1 if record.false_negative else 0,
        ))
        
        self.conn.commit()
    
    def get_reviewer_stats(self, reviewer_id: str) -> ReviewerStats:
        """Get aggregated statistics for reviewer."""
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN decision = 'approve' THEN 1 ELSE 0 END) as approvals,
                SUM(CASE WHEN decision != 'approve' THEN 1 ELSE 0 END) as rejections,
                AVG(confidence) as avg_confidence,
                AVG(latency_ms) as avg_latency,
                SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct,
                SUM(false_positive) as false_positives,
                SUM(false_negative) as false_negatives
            FROM review_records
            WHERE reviewer_id = ?
        """, (reviewer_id,))
        
        row = cursor.fetchone()
        
        if not row or row[0] == 0:
            return ReviewerStats(reviewer_id=reviewer_id)
        
        total, approvals, rejections, avg_conf, avg_latency, correct, fp, fn = row
        
        return ReviewerStats(
            reviewer_id=reviewer_id,
            total_reviews=total,
            approval_rate=approvals / total if total > 0 else 0,
            rejection_rate=rejections / total if total > 0 else 0,
            avg_confidence=avg_conf or 0,
            avg_latency_ms=avg_latency or 0,
            accuracy=correct / total if total > 0 else 0,
            false_positive_count=fp or 0,
            false_negative_count=fn or 0,
        )
    
    def simulate_batch_review(
        self,
        chunk_ids: list[int],
        reviewer_ids: list[str],
        ground_truth: dict[int, bool] | None = None,
    ) -> list[ReviewRecord]:
        """Simulate batch review of multiple chunks by multiple reviewers."""
        
        if ground_truth is None:
            ground_truth = {cid: random.random() < 0.1 for cid in chunk_ids}
        
        records = []
        
        for chunk_id in chunk_ids:
            for reviewer_id in reviewer_ids:
                record = self.simulate_review(
                    chunk_id=chunk_id,
                    reviewer_id=reviewer_id,
                    ground_truth_has_issue=ground_truth.get(chunk_id, False),
                )
                records.append(record)
        
        return records
    
    def calculate_disagreement_metrics(self) -> dict:
        """Calculate reviewer disagreement statistics."""
        
        cursor = self.conn.cursor()
        
        # Get all reviews grouped by chunk and reviewer
        cursor.execute("""
            SELECT chunk_id, reviewer_id, decision, COUNT(*) as count
            FROM review_records
            GROUP BY chunk_id, reviewer_id
            ORDER BY chunk_id
        """)
        
        reviews_by_chunk = {}
        for row in cursor.fetchall():
            chunk_id, reviewer_id, decision, count = row
            
            if chunk_id not in reviews_by_chunk:
                reviews_by_chunk[chunk_id] = []
            
            reviews_by_chunk[chunk_id].append((reviewer_id, decision))
        
        # Calculate disagreement rate
        disagreements = 0
        total_chunks_reviewed_multiple = 0
        
        for chunk_id, reviews in reviews_by_chunk.items():
            if len(reviews) > 1:
                total_chunks_reviewed_multiple += 1
                decisions = [r[1] for r in reviews]
                
                # Check if all decisions are same
                if len(set(decisions)) > 1:
                    disagreements += 1
        
        disagreement_rate = (
            disagreements / total_chunks_reviewed_multiple
            if total_chunks_reviewed_multiple > 0
            else 0
        )
        
        return {
            "total_chunks_reviewed_multiple": total_chunks_reviewed_multiple,
            "disagreement_count": disagreements,
            "disagreement_rate": disagreement_rate,
        }
    
    def export_review_summary(self, output_path: Path) -> None:
        """Export review summary report."""
        
        cursor = self.conn.cursor()
        
        # Get all reviewer stats
        cursor.execute("""
            SELECT DISTINCT reviewer_id FROM review_records
        """)
        
        reviewer_ids = [row[0] for row in cursor.fetchall()]
        
        summary = {
            "timestamp": datetime.now().isoformat(),
            "total_reviews": len(self.review_history),
            "reviewers": {},
            "disagreement_metrics": self.calculate_disagreement_metrics(),
        }
        
        for reviewer_id in reviewer_ids:
            stats = self.get_reviewer_stats(reviewer_id)
            summary["reviewers"][reviewer_id] = asdict(stats)
        
        output_path.write_text(json.dumps(summary, indent=2))


class ReviewConsensusBuilder:
    """Build consensus from multiple reviewer decisions."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
    
    def get_consensus_decision(self, chunk_id: int) -> dict:
        """Get consensus decision for chunk reviewed by multiple reviewers."""
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT reviewer_id, decision, confidence
            FROM review_records
            WHERE chunk_id = ?
            ORDER BY timestamp DESC
        """, (chunk_id,))
        
        reviews = cursor.fetchall()
        
        if not reviews:
            return {"consensus": "NO_REVIEWS", "confidence": 0}
        
        # Simple majority vote
        decisions = [r[1] for r in reviews]
        decision_counts = {}
        
        for decision in decisions:
            decision_counts[decision] = decision_counts.get(decision, 0) + 1
        
        best_decision = max(decision_counts, key=decision_counts.get)
        
        # Calculate confidence as avg confidence of reviewers who voted for consensus
        consensus_reviews = [
            r for r in reviews
            if r[1] == best_decision
        ]
        avg_confidence = (
            sum(r[2] for r in consensus_reviews) / len(consensus_reviews)
            if consensus_reviews
            else 0
        )
        
        return {
            "consensus": best_decision,
            "confidence": avg_confidence,
            "vote_count": decision_counts,
            "total_reviewers": len(reviews),
        }
    
    def get_high_disagreement_chunks(self, threshold: float = 0.5) -> list[dict]:
        """Get chunks with high reviewer disagreement."""
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT DISTINCT chunk_id FROM review_records
        """)
        
        chunk_ids = [row[0] for row in cursor.fetchall()]
        
        high_disagreement = []
        
        for chunk_id in chunk_ids:
            consensus = self.get_consensus_decision(chunk_id)
            
            # Calculate disagreement as diversity of votes
            if consensus["vote_count"]:
                max_votes = max(consensus["vote_count"].values())
                total_votes = sum(consensus["vote_count"].values())
                disagreement = 1 - (max_votes / total_votes)
                
                if disagreement > threshold:
                    high_disagreement.append({
                        "chunk_id": chunk_id,
                        "disagreement": disagreement,
                        "consensus": consensus,
                    })
        
        return sorted(high_disagreement, key=lambda x: x["disagreement"], reverse=True)
