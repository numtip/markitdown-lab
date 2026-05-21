"""
Grounded Answer QA System

Comprehensive validation of answer quality:
- Citation verification
- Missing evidence detection
- Unsupported claim detection
- Confidence scoring
"""

import sqlite3
import re
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from enum import Enum


class ClaimType(Enum):
    """Types of claims in answers"""
    FACTUAL = "factual"
    OPINION = "opinion"
    INFERENCE = "inference"
    QUANTITATIVE = "quantitative"


class EvidenceStatus(Enum):
    """Citation/evidence status"""
    WELL_CITED = "well_cited"
    PARTIALLY_CITED = "partially_cited"
    UNCITED = "uncited"
    CONTRADICTED = "contradicted"


@dataclass
class Claim:
    """Individual claim in answer"""
    claim_id: str
    text: str
    claim_type: str
    position: int  # Character position
    evidence_status: str
    supporting_sources: List[int] = field(default_factory=list)  # Source chunk IDs
    confidence: float = 0.8  # Estimator confidence


@dataclass
class CitationVerification:
    """Citation verification result"""
    timestamp: str
    answer_id: str
    total_claims: int
    well_cited: int
    partially_cited: int
    uncited: int
    contradicted: int
    citation_rate: float  # (well_cited + partially_cited) / total
    citation_accuracy: float  # % correct attributions


@dataclass
class MissingEvidenceDetection:
    """Missing evidence analysis"""
    timestamp: str
    answer_id: str
    claim_id: str
    claim_text: str
    evidence_type_needed: str  # "specific_data", "comparison", "timeline", etc.
    available_sources: int
    relevant_sources: int
    gap_severity: str  # low, medium, high


@dataclass
class UnsupportedClaimDetection:
    """Unsupported claim detection"""
    timestamp: str
    answer_id: str
    claim_id: str
    claim_text: str
    claim_type: str
    is_unsupported: bool
    confidence: float  # 0-1 confidence in assessment
    reasoning: str
    suggested_action: str  # "accept", "remove", "modify", "cite_sources"


@dataclass
class AnswerConfidenceScore:
    """Overall answer confidence assessment"""
    timestamp: str
    answer_id: str
    query: str
    overall_confidence: float  # 0-1
    citation_confidence: float  # Based on citation coverage
    claim_confidence: float  # Based on supported claims
    source_quality_confidence: float  # Based on source quality
    factors: Dict[str, float] = field(default_factory=dict)
    recommendation: str = "accept"


class ClaimExtractor:
    """Extract claims from answers"""

    def __init__(self):
        # Claim sentence patterns
        self.claim_patterns = [
            (r"^[^.!?]*[.!?]", ClaimType.FACTUAL.value),  # Sentences
            (r"[A-Z][^.!?]*(?:is|was|are|were)[^.!?]*[.!?]", ClaimType.FACTUAL.value),
            (r"[A-Z][^.!?]*(?:contains|has|includes)[^.!?]*[.!?]", ClaimType.FACTUAL.value),
        ]

    def extract_claims(self, answer: str) -> List[Claim]:
        """Extract individual claims from answer"""
        claims = []
        claim_id_counter = 0

        # Split into sentences
        sentences = re.split(r'[.!?\n]+', answer)

        for sent_idx, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence or len(sentence) < 5:
                continue

            # Determine claim type
            claim_type = ClaimType.FACTUAL.value
            if any(word in sentence.lower() for word in ["i think", "believe", "probably", "maybe"]):
                claim_type = ClaimType.OPINION.value
            elif any(word in sentence.lower() for word in ["because", "therefore", "thus"]):
                claim_type = ClaimType.INFERENCE.value
            elif re.search(r'\d+%|\d+\s*(?:units|items|percent|files)', sentence):
                claim_type = ClaimType.QUANTITATIVE.value

            position = answer.find(sentence)

            claim = Claim(
                claim_id=f"claim_{claim_id_counter}",
                text=sentence,
                claim_type=claim_type,
                position=position,
                evidence_status=EvidenceStatus.UNCITED.value,
            )

            claims.append(claim)
            claim_id_counter += 1

        return claims


class CitationVerifier:
    """Verify citations and attributions"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create citation verification tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS citation_verification (
                timestamp TEXT,
                answer_id TEXT,
                total_claims INTEGER,
                well_cited INTEGER,
                partially_cited INTEGER,
                uncited INTEGER,
                contradicted INTEGER,
                citation_rate REAL,
                citation_accuracy REAL
            )
        """)
        conn.commit()
        conn.close()

    def verify_citations(self, answer: str, claims: List[Claim],
                        source_texts: List[str], answer_id: str = "") -> CitationVerification:
        """Verify citations for claims"""
        well_cited = 0
        partially_cited = 0
        uncited = 0
        contradicted = 0

        for claim in claims:
            # Check if claim appears in sources
            found_in_sources = False
            contradicted_in_sources = False

            for source_idx, source in enumerate(source_texts):
                if claim.text.lower() in source.lower():
                    found_in_sources = True
                    claim.supporting_sources.append(source_idx)

                # Check for contradictions
                if self._is_contradicted(claim.text, source):
                    contradicted_in_sources = True

            # Categorize
            if contradicted_in_sources:
                contradicted += 1
                claim.evidence_status = EvidenceStatus.CONTRADICTED.value
            elif len(claim.supporting_sources) >= 2:
                well_cited += 1
                claim.evidence_status = EvidenceStatus.WELL_CITED.value
            elif len(claim.supporting_sources) == 1:
                partially_cited += 1
                claim.evidence_status = EvidenceStatus.PARTIALLY_CITED.value
            else:
                # Check if it's an opinion/inference
                if claim.claim_type in [ClaimType.OPINION.value, ClaimType.INFERENCE.value]:
                    partially_cited += 1
                else:
                    uncited += 1
                claim.evidence_status = EvidenceStatus.UNCITED.value

        total = len(claims)
        cited = well_cited + partially_cited
        citation_rate = cited / total if total > 0 else 0.0
        citation_accuracy = (well_cited + partially_cited) / (total - contradicted) if (total - contradicted) > 0 else 0.0

        verification = CitationVerification(
            timestamp=datetime.now().isoformat(),
            answer_id=answer_id,
            total_claims=total,
            well_cited=well_cited,
            partially_cited=partially_cited,
            uncited=uncited,
            contradicted=contradicted,
            citation_rate=citation_rate,
            citation_accuracy=citation_accuracy,
        )

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO citation_verification VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (verification.timestamp, verification.answer_id,
              verification.total_claims, verification.well_cited,
              verification.partially_cited, verification.uncited,
              verification.contradicted, verification.citation_rate,
              verification.citation_accuracy))
        conn.commit()
        conn.close()

        return verification

    def _is_contradicted(self, claim: str, source: str) -> bool:
        """Check if source contradicts claim"""
        # Extract key entities from claim
        entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', claim)

        # Check for negation patterns
        negation_patterns = ["not", "no", "never", "unlike"]

        for entity in entities:
            if entity in source:
                # Check for negation around entity
                for pattern in negation_patterns:
                    if f"{pattern} {entity}" in source or f"{entity} {pattern}" in source:
                        return True

        return False


class MissingEvidenceDetector:
    """Detect gaps in evidence"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create missing evidence tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS missing_evidence (
                timestamp TEXT,
                answer_id TEXT,
                claim_id TEXT,
                claim_text TEXT,
                evidence_type_needed TEXT,
                available_sources INTEGER,
                relevant_sources INTEGER,
                gap_severity TEXT
            )
        """)
        conn.commit()
        conn.close()

    def detect_gaps(self, claims: List[Claim], sources: List[str],
                   answer_id: str = "") -> List[MissingEvidenceDetection]:
        """Detect missing evidence for claims"""
        gaps = []

        for claim in claims:
            # Skip opinions/inferences
            if claim.claim_type in [ClaimType.OPINION.value, ClaimType.INFERENCE.value]:
                continue

            # Determine evidence type needed
            if re.search(r'\d+%|\d+\s*(?:files|items|percent)', claim.text):
                evidence_type = "specific_data"
            elif any(word in claim.text.lower() for word in ["before", "after", "when"]):
                evidence_type = "timeline"
            elif "compare" in claim.text.lower() or "vs" in claim.text.lower():
                evidence_type = "comparison"
            else:
                evidence_type = "general"

            # Count sources
            available_sources = len(sources)
            relevant_sources = len(claim.supporting_sources)

            # Determine severity
            if relevant_sources == 0:
                severity = "high"
            elif relevant_sources < available_sources / 4:
                severity = "medium"
            else:
                severity = "low"

            if relevant_sources < available_sources / 2:
                gap = MissingEvidenceDetection(
                    timestamp=datetime.now().isoformat(),
                    answer_id=answer_id,
                    claim_id=claim.claim_id,
                    claim_text=claim.text,
                    evidence_type_needed=evidence_type,
                    available_sources=available_sources,
                    relevant_sources=relevant_sources,
                    gap_severity=severity,
                )
                gaps.append(gap)

                # Store in DB
                conn = sqlite3.connect(self.db_path)
                conn.execute("""
                    INSERT INTO missing_evidence VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?)
                """, (gap.timestamp, gap.answer_id, gap.claim_id,
                      gap.claim_text, gap.evidence_type_needed,
                      gap.available_sources, gap.relevant_sources,
                      gap.gap_severity))
                conn.commit()
                conn.close()

        return gaps


class UnsupportedClaimDetector:
    """Detect unsupported claims"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create unsupported claim tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS unsupported_claims (
                timestamp TEXT,
                answer_id TEXT,
                claim_id TEXT,
                claim_text TEXT,
                claim_type TEXT,
                is_unsupported INTEGER,
                confidence REAL,
                reasoning TEXT,
                suggested_action TEXT
            )
        """)
        conn.commit()
        conn.close()

    def detect_unsupported(self, claims: List[Claim], sources: List[str],
                          answer_id: str = "") -> List[UnsupportedClaimDetection]:
        """Detect unsupported claims"""
        unsupported = []

        for claim in claims:
            # Evaluate support level
            is_unsupported = False
            confidence = 0.5
            reasoning = ""
            suggested_action = "accept"

            # Strong claims need strong support
            if claim.claim_type == ClaimType.QUANTITATIVE.value:
                if not any(re.search(r'\d+', source) for source in sources):
                    is_unsupported = True
                    confidence = 0.9
                    reasoning = "Specific numbers require supporting data"
                    suggested_action = "cite_sources"

            # Factual claims need citation
            elif claim.claim_type == ClaimType.FACTUAL.value:
                if len(claim.supporting_sources) == 0:
                    is_unsupported = True
                    confidence = 0.8
                    reasoning = "Factual claims need evidence"
                    suggested_action = "remove"

            # Check for strong opinion words
            if any(word in claim.text.lower() for word in ["definitely", "definitely", "always", "never"]):
                if len(claim.supporting_sources) < 2:
                    is_unsupported = True
                    confidence = 0.7
                    reasoning = "Absolute claims need strong support"
                    suggested_action = "modify"

            if is_unsupported or confidence > 0.6:
                detection = UnsupportedClaimDetection(
                    timestamp=datetime.now().isoformat(),
                    answer_id=answer_id,
                    claim_id=claim.claim_id,
                    claim_text=claim.text,
                    claim_type=claim.claim_type,
                    is_unsupported=is_unsupported,
                    confidence=confidence,
                    reasoning=reasoning,
                    suggested_action=suggested_action,
                )
                unsupported.append(detection)

                # Store in DB
                conn = sqlite3.connect(self.db_path)
                conn.execute("""
                    INSERT INTO unsupported_claims VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (detection.timestamp, detection.answer_id,
                      detection.claim_id, detection.claim_text,
                      detection.claim_type, int(detection.is_unsupported),
                      detection.confidence, detection.reasoning,
                      detection.suggested_action))
                conn.commit()
                conn.close()

        return unsupported


class AnswerConfidenceScorer:
    """Score overall answer confidence"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create confidence scoring tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS answer_confidence_scores (
                timestamp TEXT,
                answer_id TEXT,
                query TEXT,
                overall_confidence REAL,
                citation_confidence REAL,
                claim_confidence REAL,
                source_quality_confidence REAL,
                factors TEXT,
                recommendation TEXT
            )
        """)
        conn.commit()
        conn.close()

    def score_answer(self, answer: str, query: str, claims: List[Claim],
                    citation_verification: CitationVerification,
                    unsupported_claims: List[UnsupportedClaimDetection],
                    source_quality: float = 0.8,
                    answer_id: str = "") -> AnswerConfidenceScore:
        """Score overall answer confidence"""

        # Citation confidence (40% weight)
        citation_confidence = citation_verification.citation_rate

        # Claim confidence (30% weight)
        unsupported_count = sum(1 for u in unsupported_claims if u.is_unsupported)
        claim_confidence = 1.0 - (unsupported_count / len(claims)) if claims else 1.0

        # Source quality confidence (20% weight)
        source_quality_confidence = source_quality

        # Length confidence (10% weight) - longer doesn't always mean better
        length_confidence = min(1.0, len(answer) / 500)  # Good length around 500 chars

        # Overall weighted score
        overall_confidence = (
            citation_confidence * 0.4 +
            claim_confidence * 0.3 +
            source_quality_confidence * 0.2 +
            length_confidence * 0.1
        )

        # Recommendation
        if overall_confidence > 0.85:
            recommendation = "accept"
        elif overall_confidence > 0.70:
            recommendation = "accept_with_review"
        elif overall_confidence > 0.50:
            recommendation = "revise"
        else:
            recommendation = "reject"

        score = AnswerConfidenceScore(
            timestamp=datetime.now().isoformat(),
            answer_id=answer_id,
            query=query,
            overall_confidence=overall_confidence,
            citation_confidence=citation_confidence,
            claim_confidence=claim_confidence,
            source_quality_confidence=source_quality_confidence,
            factors={
                "citation_rate": citation_verification.citation_rate,
                "unsupported_claims": unsupported_count,
                "source_quality": source_quality,
                "answer_length": len(answer),
            },
            recommendation=recommendation,
        )

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO answer_confidence_scores VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (score.timestamp, score.answer_id, score.query,
              score.overall_confidence, score.citation_confidence,
              score.claim_confidence, score.source_quality_confidence,
              json.dumps(score.factors), score.recommendation))
        conn.commit()
        conn.close()

        return score


class GroundedAnswerQA:
    """Master grounded-answer QA system"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.claim_extractor = ClaimExtractor()
        self.citation_verifier = CitationVerifier(db_path)
        self.missing_evidence_detector = MissingEvidenceDetector(db_path)
        self.unsupported_detector = UnsupportedClaimDetector(db_path)
        self.confidence_scorer = AnswerConfidenceScorer(db_path)

    def evaluate_answer(self, answer: str, query: str, sources: List[str],
                       source_quality: float = 0.8,
                       answer_id: str = "") -> Dict:
        """Comprehensive answer evaluation"""

        # Extract claims
        claims = self.claim_extractor.extract_claims(answer)

        # Verify citations
        citations = self.citation_verifier.verify_citations(
            answer, claims, sources, answer_id
        )

        # Detect missing evidence
        gaps = self.missing_evidence_detector.detect_gaps(
            claims, sources, answer_id
        )

        # Detect unsupported claims
        unsupported = self.unsupported_detector.detect_unsupported(
            claims, sources, answer_id
        )

        # Score confidence
        confidence = self.confidence_scorer.score_answer(
            answer, query, claims, citations, unsupported,
            source_quality, answer_id
        )

        return {
            "answer_id": answer_id,
            "query": query,
            "claims_total": len(claims),
            "citation_analysis": asdict(citations),
            "missing_evidence": [asdict(g) for g in gaps],
            "unsupported_claims": [asdict(u) for u in unsupported],
            "confidence_score": asdict(confidence),
            "quality_tier": "production" if confidence.overall_confidence > 0.85
                           else "acceptable" if confidence.overall_confidence > 0.70
                           else "needs_revision",
        }
