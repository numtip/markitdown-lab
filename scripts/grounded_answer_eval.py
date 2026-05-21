#!/usr/bin/env python3
"""
Grounded-Answer Evaluation

Evaluate grounded-answer quality:
- Hallucination scoring
- Citation completeness
- Missing-context detection
- Answer usefulness scoring
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class HallucinationIndicator:
    """Indicator of potential hallucination."""
    type: str  # "factual_contradiction", "unsupported_claim", "fabricated_date"
    severity: str  # "low", "medium", "high"
    description: str
    affected_text: str
    suggested_fix: str


@dataclass
class CitationAnalysis:
    """Analysis of citation completeness."""
    total_claims: int
    cited_claims: int
    citation_rate: float  # 0-1
    orphan_claims: list[str]
    citation_quality_score: float  # 0-1


@dataclass
class ContextGapAnalysis:
    """Analysis of missing context."""
    query: str
    answer: str
    potential_gaps: list[str]
    gap_severity: str  # "low", "medium", "high"
    context_coverage_score: float  # 0-1


@dataclass
class Usefulness:
    """Usefulness evaluation."""
    relevance_to_query: float  # 0-1
    actionability: float  # 0-1
    clarity: float  # 0-1
    completeness: float  # 0-1
    overall_score: float  # 0-1


class HallucinationDetector:
    """Detects potential hallucinations in LLM answers."""
    
    def __init__(self) -> None:
        # Common hallucination patterns
        self.date_pattern = r'\b(20\d{2}|19\d{2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b'
        self.entity_pattern = r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'  # Proper names
        self.statistic_pattern = r'\b\d+\.?\d*%?\b'
    
    def detect_hallucinations(
        self,
        answer: str,
        sources: list[str],
        query: str,
    ) -> list[HallucinationIndicator]:
        """Detect potential hallucinations in answer."""
        
        indicators = []
        
        # Check for claims not supported by sources
        sentences = re.split(r'[.!?]+', answer)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if sentence has supporting evidence
            if not self._is_supported_by_sources(sentence, sources):
                # May be hallucination
                if self._looks_factual(sentence):
                    indicators.append(HallucinationIndicator(
                        type="unsupported_claim",
                        severity="medium",
                        description="Claim not directly found in sources",
                        affected_text=sentence[:100],
                        suggested_fix="Verify against source documents",
                    ))
        
        # Check for contradictions
        contradictions = self._find_contradictions(answer, sources)
        indicators.extend(contradictions)
        
        # Check for fabricated specifics
        fabrications = self._detect_fabricated_specifics(answer, sources)
        indicators.extend(fabrications)
        
        return indicators
    
    def _is_supported_by_sources(self, sentence: str, sources: list[str]) -> bool:
        """Check if sentence is supported by sources."""
        
        # Simple check: does sentence text appear in any source?
        sentence_lower = sentence.lower()
        
        for source in sources:
            if sentence_lower in source.lower():
                return True
        
        # Check for key phrase overlap
        key_words = set(word for word in sentence.lower().split() if len(word) > 4)
        
        for source in sources:
            source_words = set(word.lower() for word in source.split())
            overlap = len(key_words & source_words)
            
            if overlap >= max(2, len(key_words) // 2):
                return True
        
        return False
    
    def _looks_factual(self, sentence: str) -> bool:
        """Check if sentence looks factual (vs opinion)."""
        
        opinion_markers = [
            "I think", "I believe", "in my opinion", "seems", "appears",
            "might be", "could be", "arguably", "perhaps",
        ]
        
        sentence_lower = sentence.lower()
        
        for marker in opinion_markers:
            if marker in sentence_lower:
                return False
        
        # Check if sentence has factual indicators
        return any(pattern in sentence for pattern in ["is", "was", "are", "were"])
    
    def _find_contradictions(
        self,
        answer: str,
        sources: list[str],
    ) -> list[HallucinationIndicator]:
        """Find explicit contradictions between answer and sources."""
        
        contradictions = []
        
        # Look for contradictory keywords
        contradiction_pairs = [
            ("was not", "was"),
            ("never", "always"),
            ("disabled", "enabled"),
            ("failed", "succeeded"),
        ]
        
        for pos, neg in contradiction_pairs:
            if pos in answer.lower():
                for source in sources:
                    if neg in source.lower():
                        contradictions.append(HallucinationIndicator(
                            type="factual_contradiction",
                            severity="high",
                            description=f"Answer says '{pos}' but source says '{neg}'",
                            affected_text=answer[:100],
                            suggested_fix="Reconcile with source content",
                        ))
        
        return contradictions
    
    def _detect_fabricated_specifics(
        self,
        answer: str,
        sources: list[str],
    ) -> list[HallucinationIndicator]:
        """Detect fabricated specific details (dates, numbers, names)."""
        
        fabrications = []
        
        # Extract dates from answer
        answer_dates = re.findall(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b', answer)
        
        # Check if these dates appear in sources
        sources_text = " ".join(sources).lower()
        
        for date in answer_dates:
            date_lower = date.lower()
            if date_lower not in sources_text:
                fabrications.append(HallucinationIndicator(
                    type="fabricated_date",
                    severity="high",
                    description=f"Specific date not found in sources: {date}",
                    affected_text=date,
                    suggested_fix="Remove specific date or verify source",
                ))
        
        return fabrications
    
    def get_hallucination_score(
        self,
        indicators: list[HallucinationIndicator],
    ) -> float:
        """Convert indicators to hallucination risk score (0-1)."""
        
        if not indicators:
            return 0.0
        
        # Weight by severity
        severity_weight = {
            "low": 0.1,
            "medium": 0.3,
            "high": 0.8,
        }
        
        total_weight = sum(severity_weight.get(ind.severity, 0.1) for ind in indicators)
        
        # Normalize to 0-1 (assume max 5 high-severity indicators = 1.0)
        max_weight = 5 * 0.8
        
        return min(1.0, total_weight / max_weight)


class CitationAnalyzer:
    """Analyzes citation completeness and quality."""
    
    def analyze_citations(
        self,
        answer: str,
        sources: list[str],
    ) -> CitationAnalysis:
        """Analyze citation completeness."""
        
        # Extract citation pattern [Source: filename]
        citations = re.findall(r'\[Source:\s*([^\]]+)\]', answer)
        
        # Count factual claims
        sentences = re.split(r'[.!?]+', answer)
        factual_sentences = [
            s.strip() for s in sentences
            if s.strip() and not self._is_opinion(s.strip())
        ]
        
        # Check which claims have citations
        cited_claims = 0
        orphan_claims = []
        
        for claim in factual_sentences:
            # Simple heuristic: if claim appears between citations, consider it cited
            if self._is_claimed_cited(claim, answer):
                cited_claims += 1
            else:
                orphan_claims.append(claim[:100])
        
        citation_rate = cited_claims / len(factual_sentences) if factual_sentences else 0
        
        # Quality score based on coverage and citation specificity
        quality = (citation_rate * 0.7) + (len(citations) / max(len(sources), 1) * 0.3)
        quality = min(1.0, max(0.0, quality))
        
        return CitationAnalysis(
            total_claims=len(factual_sentences),
            cited_claims=cited_claims,
            citation_rate=citation_rate,
            orphan_claims=orphan_claims,
            citation_quality_score=quality,
        )
    
    def _is_opinion(self, text: str) -> bool:
        """Check if text is opinion vs factual."""
        
        opinion_markers = ["I think", "I believe", "might", "could", "seems"]
        return any(marker.lower() in text.lower() for marker in opinion_markers)
    
    def _is_claimed_cited(self, claim: str, answer: str) -> bool:
        """Check if claim is cited in answer."""
        
        # Find position of claim in answer
        pos = answer.find(claim)
        
        if pos == -1:
            return False
        
        # Look for citation near claim (before and after)
        window_before = answer[max(0, pos - 200):pos]
        window_after = answer[pos + len(claim):min(len(answer), pos + len(claim) + 200)]
        
        has_citation = "[Source:" in window_before or "[Source:" in window_after
        
        return has_citation


class ContextGapDetector:
    """Detects gaps in context coverage."""
    
    def detect_gaps(
        self,
        query: str,
        answer: str,
        sources: list[str],
    ) -> ContextGapAnalysis:
        """Detect potential context gaps."""
        
        gaps = []
        
        # Extract question terms from query
        query_terms = set(
            word.lower() for word in query.split()
            if len(word) > 3 and word.lower() not in ["what", "when", "where", "how", "why"]
        )
        
        # Extract answer terms
        answer_terms = set(word.lower() for word in answer.split() if len(word) > 3)
        
        # Check for unanswered query aspects
        sources_text = " ".join(sources).lower()
        
        for term in query_terms:
            if term not in sources_text:
                gaps.append(f"Query term '{term}' not found in sources")
            elif term not in answer_terms:
                gaps.append(f"Query term '{term}' in sources but not in answer")
        
        # Coverage calculation
        covered_terms = len(query_terms & answer_terms)
        coverage = covered_terms / len(query_terms) if query_terms else 1.0
        
        # Severity based on coverage
        severity = "high" if coverage < 0.5 else "medium" if coverage < 0.8 else "low"
        
        return ContextGapAnalysis(
            query=query,
            answer=answer,
            potential_gaps=gaps,
            gap_severity=severity,
            context_coverage_score=coverage,
        )


class UsefulnessEvaluator:
    """Evaluates answer usefulness."""
    
    def evaluate(self, query: str, answer: str) -> Usefulness:
        """Evaluate answer usefulness across dimensions."""
        
        # Relevance: does answer address query
        relevance = self._score_relevance(query, answer)
        
        # Actionability: can user act on this
        actionability = self._score_actionability(answer)
        
        # Clarity: is answer easy to understand
        clarity = self._score_clarity(answer)
        
        # Completeness: does answer fully answer query
        completeness = self._score_completeness(query, answer)
        
        # Overall: weighted average
        overall = (
            (relevance * 0.3) +
            (actionability * 0.2) +
            (clarity * 0.25) +
            (completeness * 0.25)
        )
        
        return Usefulness(
            relevance_to_query=relevance,
            actionability=actionability,
            clarity=clarity,
            completeness=completeness,
            overall_score=overall,
        )
    
    def _score_relevance(self, query: str, answer: str) -> float:
        """Score answer relevance to query."""
        
        query_words = set(word.lower() for word in query.split() if len(word) > 3)
        answer_words = set(word.lower() for word in answer.split() if len(word) > 3)
        
        if not query_words:
            return 0.5
        
        overlap = len(query_words & answer_words)
        relevance = overlap / len(query_words)
        
        return min(1.0, relevance)
    
    def _score_actionability(self, answer: str) -> float:
        """Score if answer contains actionable information."""
        
        action_words = ["can", "should", "must", "do", "try", "enable", "disable"]
        action_count = sum(
            1 for word in action_words
            if word in answer.lower()
        )
        
        # Also check for specific instructions (numbers, steps)
        has_steps = bool(re.search(r'\b(step|phase|stage|process)\s+\d+', answer, re.IGNORECASE))
        has_commands = bool(re.search(r'`[^`]+`', answer))  # Code blocks
        
        score = (
            (action_count / len(action_words)) * 0.4 +
            (0.3 if has_steps else 0) +
            (0.3 if has_commands else 0)
        )
        
        return min(1.0, score)
    
    def _score_clarity(self, answer: str) -> float:
        """Score answer clarity."""
        
        # Simple heuristics
        avg_sentence_length = len(answer.split()) / max(1, len(re.split(r'[.!?]+', answer)))
        
        # Clarity decreases with very long sentences (>25 words)
        clarity = 1.0 if avg_sentence_length < 25 else max(0.5, 1.0 - (avg_sentence_length - 25) / 50)
        
        # Decrease for too-short answers
        if len(answer.split()) < 20:
            clarity *= 0.7
        
        return min(1.0, clarity)
    
    def _score_completeness(self, query: str, answer: str) -> float:
        """Score answer completeness."""
        
        # Longer answers generally more complete (but not infinitely)
        base_score = min(1.0, len(answer.split()) / 100)  # 100 words = full score
        
        # Check for common incomplete patterns
        incomplete_patterns = [
            "more information", "further details", "see", "refer to",
        ]
        
        has_incomplete = any(
            pattern in answer.lower()
            for pattern in incomplete_patterns
        )
        
        if has_incomplete:
            base_score *= 0.8
        
        return base_score


class GroundedAnswerEvaluator:
    """Master evaluator combining all checks."""
    
    def __init__(self) -> None:
        self.hallucination_detector = HallucinationDetector()
        self.citation_analyzer = CitationAnalyzer()
        self.gap_detector = ContextGapDetector()
        self.usefulness_evaluator = UsefulnessEvaluator()
    
    def evaluate(
        self,
        query: str,
        answer: str,
        sources: list[str],
    ) -> dict:
        """Comprehensive evaluation of grounded answer."""
        
        hallucinations = self.hallucination_detector.detect_hallucinations(
            answer, sources, query
        )
        hallucination_score = self.hallucination_detector.get_hallucination_score(hallucinations)
        
        citations = self.citation_analyzer.analyze_citations(answer, sources)
        
        gaps = self.gap_detector.detect_gaps(query, answer, sources)
        
        usefulness = self.usefulness_evaluator.evaluate(query, answer)
        
        # Overall quality score
        overall_quality = (
            (1.0 - hallucination_score) * 0.3 +  # Lower hallucination = better
            citations.citation_quality_score * 0.2 +
            gaps.context_coverage_score * 0.2 +
            usefulness.overall_score * 0.3
        )
        
        return {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "hallucination_risk": hallucination_score,
            "hallucination_indicators": [asdict(h) for h in hallucinations],
            "citation_analysis": asdict(citations),
            "context_gaps": asdict(gaps),
            "usefulness": asdict(usefulness),
            "overall_quality_score": overall_quality,
            "recommendation": self._get_recommendation(
                hallucination_score,
                citations.citation_quality_score,
                gaps.context_coverage_score,
                overall_quality,
            ),
        }
    
    def _get_recommendation(
        self,
        hallucination_score: float,
        citation_quality: float,
        gap_coverage: float,
        overall_quality: float,
    ) -> str:
        """Generate recommendation."""
        
        if hallucination_score > 0.7:
            return "HIGH RISK: Hallucination indicators present. Manual review required before publication."
        elif citation_quality < 0.5:
            return "MEDIUM RISK: Citation quality poor. Add sources or citations."
        elif gap_coverage < 0.6:
            return "MEDIUM RISK: Context coverage incomplete. May need additional sources."
        elif overall_quality < 0.6:
            return "REVIEW: Answer needs improvement in multiple areas."
        elif overall_quality < 0.75:
            return "ACCEPTABLE: Minor improvements recommended."
        else:
            return "EXCELLENT: Answer meets quality standards."
