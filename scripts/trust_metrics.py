"""
Trust Metrics - User confidence scoring, citation usefulness, evidence readability, explainability.

Tracks:
- User confidence in answers (how sure user feels about answer)
- Citation usefulness (do citations help user understand?)
- Evidence readability (can user understand the evidence presented?)
- Answer explainability (can user follow reasoning?)
"""

import sqlite3
import json
from dataclasses import dataclass, asdict, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class ConfidenceLevel(Enum):
    """User confidence in answer."""
    VERY_LOW = "very_low"           # 0-20%
    LOW = "low"                     # 20-40%
    MODERATE = "moderate"           # 40-60%
    HIGH = "high"                   # 60-80%
    VERY_HIGH = "very_high"         # 80-100%


class CitationUsefulness(Enum):
    """How useful citations are to user."""
    NOT_PRESENT = "not_present"     # No citations
    UNHELPFUL = "unhelpful"         # Citations don't clarify
    SOMEWHAT_HELPFUL = "somewhat"   # Help a bit
    HELPFUL = "helpful"             # Good support
    ESSENTIAL = "essential"         # Can't understand without


class EvidenceReadability(Enum):
    """How easy evidence is to understand."""
    VERY_HARD = "very_hard"         # Confusing, unclear
    HARD = "hard"                   # Difficult to parse
    NEUTRAL = "neutral"             # Okay, reasonable
    EASY = "easy"                   # Clear, understandable
    VERY_EASY = "very_easy"         # Crystal clear


class ExplainabilityScore(Enum):
    """How well answer explains reasoning."""
    POOR = "poor"                   # No explanation
    FAIR = "fair"                   # Minimal explanation
    GOOD = "good"                   # Clear reasoning
    EXCELLENT = "excellent"         # Well explained


@dataclass
class UserConfidenceScore:
    """User's confidence in an answer."""
    answer_id: int
    user_id: str
    confidence_level: str            # VERY_LOW to VERY_HIGH
    confidence_pct: float            # 0-100
    reasoning: str                   # Why confident/not confident
    adjustments: Dict[str, int] = field(default_factory=dict)  # Factors affecting confidence
    
    # Factors affecting confidence
    citation_confidence_impact: float = 0.0  # How much citations helped
    evidence_clarity_impact: float = 0.0     # How much clarity helped
    previous_success_impact: float = 0.0     # Historical performance
    source_reputation_impact: float = 0.0    # Trust in sources
    

@dataclass
class CitationUsefulness Report:
    """Assessment of citation usefulness."""
    answer_id: int
    citation_count: int
    citation_quality: float          # 0-1, average quality
    usefulness_level: str            # NOT_PRESENT to ESSENTIAL
    user_rating: Optional[int]       # 1-5 if user rated
    reasons: List[str]               # Why useful/not useful


@dataclass
class EvidenceReadabilityScore:
    """Readability of evidence presented."""
    answer_id: int
    total_evidence_chunks: int
    avg_chunk_complexity: float      # 0-1 (low=easy, high=complex)
    readability_level: str           # VERY_HARD to VERY_EASY
    technical_terms_count: int
    defined_terms: int               # How many explained
    definition_rate: float           # defined / total_terms
    user_understanding_pct: float    # 0-100, user reported


@dataclass
class AnswerExplainability:
    """How well answer explains reasoning."""
    answer_id: int
    reasoning_steps: int             # Number of logical steps
    step_clarity: float              # 0-1, average clarity per step
    conclusion_justified: bool       # Is conclusion logically justified?
    explainability_score: str        # POOR to EXCELLENT
    user_followed_logic: bool        # Could user follow the reasoning?
    jump_points: List[str] = field(default_factory=list)  # Where logic jumps
    

@dataclass
class ComprehensiveTrustProfile:
    """Complete trust profile for an answer."""
    answer_id: int
    user_id: str
    timestamp: str
    confidence_score: float          # 0-100
    citation_usefulness: float       # 0-100
    evidence_readability: float      # 0-100
    explainability: float            # 0-100
    overall_trust: float             # Weighted average
    recommendation: str              # "trust", "caution", "verify"
    issues: List[str] = field(default_factory=list)


class UserConfidenceScoringEngine:
    """Track and analyze user confidence in answers."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS user_confidence_scores (
                score_id TEXT PRIMARY KEY,
                answer_id INT,
                user_id TEXT,
                confidence_level TEXT,
                confidence_pct REAL,
                reasoning TEXT,
                adjustments TEXT,
                citation_impact REAL,
                evidence_impact REAL,
                success_impact REAL,
                reputation_impact REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_confidence(self, score: UserConfidenceScore) -> UserConfidenceScore:
        """Record user confidence in answer."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        score_id = f"conf_{score.answer_id}_{score.user_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO user_confidence_scores
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            score_id,
            score.answer_id,
            score.user_id,
            score.confidence_level,
            score.confidence_pct,
            score.reasoning,
            json.dumps(score.adjustments),
            score.citation_confidence_impact,
            score.evidence_clarity_impact,
            score.previous_success_impact,
            score.source_reputation_impact,
            now
        ))
        
        conn.commit()
        conn.close()
        return score
    
    def get_average_confidence(self, answer_id: int) -> float:
        """Get average confidence across users."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT AVG(confidence_pct) FROM user_confidence_scores
            WHERE answer_id = ?
        ''', (answer_id,))
        
        result = c.fetchone()[0]
        conn.close()
        
        return result or 0.0
    
    def classify_confidence(self, confidence_pct: float) -> str:
        """Classify confidence percentage."""
        if confidence_pct >= 80:
            return ConfidenceLevel.VERY_HIGH.value
        elif confidence_pct >= 60:
            return ConfidenceLevel.HIGH.value
        elif confidence_pct >= 40:
            return ConfidenceLevel.MODERATE.value
        elif confidence_pct >= 20:
            return ConfidenceLevel.LOW.value
        else:
            return ConfidenceLevel.VERY_LOW.value


class CitationUsefulnessAnalyzer:
    """Analyze how useful citations are."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS citation_usefulness (
                usefulness_id TEXT PRIMARY KEY,
                answer_id INT,
                citation_count INT,
                citation_quality REAL,
                usefulness_level TEXT,
                user_rating INT,
                reasons TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_usefulness(self, report: CitationUsefulnessReport) -> CitationUsefulnessReport:
        """Record citation usefulness assessment."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        usefulness_id = f"cit_use_{report.answer_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO citation_usefulness
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            usefulness_id,
            report.answer_id,
            report.citation_count,
            report.citation_quality,
            report.usefulness_level,
            report.user_rating,
            json.dumps(report.reasons),
            now
        ))
        
        conn.commit()
        conn.close()
        return report
    
    def assess_usefulness(
        self,
        answer_id: int,
        citation_count: int,
        avg_quality: float,
        user_rating: Optional[int] = None
    ) -> CitationUsefulnessReport:
        """Assess citation usefulness."""
        
        # Determine usefulness level
        if citation_count == 0:
            usefulness_level = CitationUsefulness.NOT_PRESENT.value
        elif avg_quality < 0.4:
            usefulness_level = CitationUsefulness.UNHELPFUL.value
        elif avg_quality < 0.6:
            usefulness_level = CitationUsefulness.SOMEWHAT_HELPFUL.value
        elif avg_quality < 0.8:
            usefulness_level = CitationUsefulness.HELPFUL.value
        else:
            usefulness_level = CitationUsefulness.ESSENTIAL.value
        
        reasons = []
        if citation_count == 0:
            reasons.append("No citations provided")
        if avg_quality < 0.5:
            reasons.append("Low quality citations")
        if user_rating and user_rating < 3:
            reasons.append("User rated citations low")
        
        report = CitationUsefulnessReport(
            answer_id=answer_id,
            citation_count=citation_count,
            citation_quality=avg_quality,
            usefulness_level=usefulness_level,
            user_rating=user_rating,
            reasons=reasons
        )
        
        return self.record_usefulness(report)


class EvidenceReadabilityAnalyzer:
    """Analyze readability of evidence presented."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS evidence_readability (
                readability_id TEXT PRIMARY KEY,
                answer_id INT,
                total_chunks INT,
                avg_complexity REAL,
                readability_level TEXT,
                technical_terms INT,
                defined_terms INT,
                definition_rate REAL,
                user_understanding REAL,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_readability(self, score: EvidenceReadabilityScore) -> EvidenceReadabilityScore:
        """Record evidence readability."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        readability_id = f"read_{score.answer_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO evidence_readability
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            readability_id,
            score.answer_id,
            score.total_evidence_chunks,
            score.avg_chunk_complexity,
            score.readability_level,
            score.technical_terms_count,
            score.defined_terms,
            score.definition_rate,
            score.user_understanding_pct,
            now
        ))
        
        conn.commit()
        conn.close()
        return score
    
    def assess_readability(
        self,
        answer_id: int,
        total_chunks: int,
        avg_complexity: float,
        technical_terms: int,
        defined_terms: int,
        user_understanding: float
    ) -> EvidenceReadabilityScore:
        """Assess evidence readability."""
        
        definition_rate = defined_terms / technical_terms if technical_terms > 0 else 1.0
        
        # Classify readability
        if avg_complexity < 0.3 and definition_rate > 0.8:
            level = EvidenceReadability.VERY_EASY.value
        elif avg_complexity < 0.5 and definition_rate > 0.6:
            level = EvidenceReadability.EASY.value
        elif avg_complexity < 0.7:
            level = EvidenceReadability.NEUTRAL.value
        elif avg_complexity < 0.85:
            level = EvidenceReadability.HARD.value
        else:
            level = EvidenceReadability.VERY_HARD.value
        
        score = EvidenceReadabilityScore(
            answer_id=answer_id,
            total_evidence_chunks=total_chunks,
            avg_chunk_complexity=avg_complexity,
            readability_level=level,
            technical_terms_count=technical_terms,
            defined_terms=defined_terms,
            definition_rate=definition_rate,
            user_understanding_pct=user_understanding
        )
        
        return self.record_readability(score)


class AnswerExplainabilityAnalyzer:
    """Analyze answer explainability and reasoning clarity."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS answer_explainability (
                explainability_id TEXT PRIMARY KEY,
                answer_id INT,
                reasoning_steps INT,
                step_clarity REAL,
                conclusion_justified INT,
                explainability_score TEXT,
                user_followed_logic INT,
                jump_points TEXT,
                created_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def record_explainability(self, score: AnswerExplainability) -> AnswerExplainability:
        """Record answer explainability."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        explainability_id = f"expl_{score.answer_id}_{int(datetime.now().timestamp())}"
        
        c.execute('''
            INSERT INTO answer_explainability
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            explainability_id,
            score.answer_id,
            score.reasoning_steps,
            score.step_clarity,
            1 if score.conclusion_justified else 0,
            score.explainability_score,
            1 if score.user_followed_logic else 0,
            json.dumps(score.jump_points),
            now
        ))
        
        conn.commit()
        conn.close()
        return score
    
    def assess_explainability(
        self,
        answer_id: int,
        reasoning_steps: int,
        avg_step_clarity: float,
        conclusion_justified: bool,
        user_followed: bool,
        jump_points: List[str]
    ) -> AnswerExplainability:
        """Assess answer explainability."""
        
        # Classify explainability
        if avg_step_clarity >= 0.85 and conclusion_justified and len(jump_points) == 0:
            score = ExplainabilityScore.EXCELLENT.value
        elif avg_step_clarity >= 0.7 and conclusion_justified:
            score = ExplainabilityScore.GOOD.value
        elif avg_step_clarity >= 0.5:
            score = ExplainabilityScore.FAIR.value
        else:
            score = ExplainabilityScore.POOR.value
        
        explainability = AnswerExplainability(
            answer_id=answer_id,
            reasoning_steps=reasoning_steps,
            step_clarity=avg_step_clarity,
            conclusion_justified=conclusion_justified,
            explainability_score=score,
            user_followed_logic=user_followed,
            jump_points=jump_points
        )
        
        return self.record_explainability(explainability)


class TrustMetricsEngine:
    """Master orchestrator for trust metrics."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.confidence = UserConfidenceScoringEngine(db_path)
        self.citations = CitationUsefulnessAnalyzer(db_path)
        self.readability = EvidenceReadabilityAnalyzer(db_path)
        self.explainability = AnswerExplainabilityAnalyzer(db_path)
    
    def assess_answer_trust(
        self,
        answer_id: int,
        user_id: str,
        user_confidence: float,
        citation_quality: float,
        evidence_complexity: float,
        reasoning_clarity: float
    ) -> ComprehensiveTrustProfile:
        """Comprehensive trust assessment."""
        
        profile = ComprehensiveTrustProfile(
            answer_id=answer_id,
            user_id=user_id,
            timestamp=datetime.now().isoformat(),
            confidence_score=user_confidence,
            citation_usefulness=citation_quality * 100,
            evidence_readability=(1 - evidence_complexity) * 100,
            explainability=reasoning_clarity * 100,
            overall_trust=0.0,  # Will calculate below
            recommendation=""   # Will determine below
        )
        
        # Calculate weighted overall trust
        profile.overall_trust = (
            user_confidence * 0.30 +
            citation_quality * 100 * 0.25 +
            (1 - evidence_complexity) * 100 * 0.25 +
            reasoning_clarity * 100 * 0.20
        )
        
        # Determine recommendation
        if profile.overall_trust >= 80:
            profile.recommendation = "trust"
        elif profile.overall_trust >= 60:
            profile.recommendation = "caution"
        else:
            profile.recommendation = "verify"
            
            # Identify issues
            if user_confidence < 50:
                profile.issues.append("Low user confidence")
            if citation_quality < 0.6:
                profile.issues.append("Poor citation quality")
            if evidence_complexity > 0.7:
                profile.issues.append("Complex evidence")
            if reasoning_clarity < 0.6:
                profile.issues.append("Unclear reasoning")
        
        return profile


if __name__ == "__main__":
    # Example usage
    db_path = "output/index.db"
    
    engine = TrustMetricsEngine(db_path)
    profile = engine.assess_answer_trust(
        answer_id=1,
        user_id="user_001",
        user_confidence=75.0,
        citation_quality=0.85,
        evidence_complexity=0.45,
        reasoning_clarity=0.88
    )
    print(json.dumps(asdict(profile), indent=2, default=str))
