#!/usr/bin/env python3
"""
Citation Quality Assessment

Improve citation quality metrics:
- Relevance highlighting (how relevant is citation to claim?)
- Inline evidence summaries (what does evidence actually say?)
- Citation readability scoring (can user understand it?)
- Evidence usefulness ranking (will this help user decide?)
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class CitationRelevanceLevel(Enum):
    """How relevant citation is to claim."""
    NOT_RELEVANT = "not_relevant"  # 0-20%
    WEAKLY_RELEVANT = "weakly_relevant"  # 20-40%
    MODERATELY_RELEVANT = "moderately_relevant"  # 40-60%
    HIGHLY_RELEVANT = "highly_relevant"  # 60-80%
    DIRECTLY_PROVES = "directly_proves"  # 80-100%


class EvidenceUsefulness(Enum):
    """Will evidence help user make decision?"""
    UNHELPFUL = "unhelpful"  # Doesn't inform decision
    BARELY_HELPFUL = "barely_helpful"  # Minimal insight
    SOMEWHAT_HELPFUL = "somewhat_helpful"  # Provides context
    HELPFUL = "helpful"  # Clear decision support
    ESSENTIAL = "essential"  # Critical for understanding


class CitationReadability(Enum):
    """Can typical user understand the citation?"""
    INCOMPREHENSIBLE = "incomprehensible"  # Too technical/unclear
    DIFFICULT = "difficult"  # Requires effort
    MODERATE = "moderate"  # Reasonable effort
    EASY = "easy"  # Clear and straightforward
    VERY_EASY = "very_easy"  # Obvious meaning


@dataclass
class RelevanceAnalysis:
    """Analysis of citation-to-claim relevance."""
    citation_id: str
    claim_text: str
    citation_text: str
    citation_source: str
    
    # Relevance scoring
    relevance_score: float  # 0-1
    relevance_level: str  # CitationRelevanceLevel
    relevance_explanation: str
    
    # Supporting evidence
    shared_concepts: list[str] = field(default_factory=list)
    concept_overlap_pct: float = 0.0
    
    # Issues identified
    relevance_gaps: list[str] = field(default_factory=list)
    potential_misinterpretation: Optional[str] = None
    
    # Improvement suggestions
    better_citations: list[dict] = field(default_factory=list)
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class InlineEvidenceSummary:
    """What evidence actually claims."""
    evidence_id: str
    source: str
    full_text: str
    
    # Extracted claims
    key_claims: list[str] = field(default_factory=list)
    quantified_findings: dict = field(default_factory=dict)  # {"metric": value}
    caveats_and_limitations: list[str] = field(default_factory=list)
    
    # Context
    context_from_surrounding_text: str = ""
    confidence_language: list[str] = field(default_factory=list)  # "may", "likely", etc.
    
    # Summarization
    one_sentence_summary: str = ""
    main_takeaway: str = ""
    
    # Utility
    useful_for_decision: bool = True
    applies_to_user_context: bool = True
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class CitationReadabilityScore:
    """How readable is a citation?"""
    citation_id: str
    citation_text: str
    source: str
    
    # Readability factors
    reading_level: str  # "elementary", "high_school", "college", "expert"
    reading_level_score: float  # 0-1
    
    # Components
    jargon_density: float  # 0-1 (how much technical terms)
    sentence_complexity: float  # 0-1 (avg words per sentence / 15)
    paragraph_clarity: float  # 0-1 (logical flow)
    
    # Overall
    readability_score: float  # 0-1
    readability_level: str  # CitationReadability enum
    
    # Accessibility issues
    accessibility_issues: list[str] = field(default_factory=list)
    improvement_suggestions: list[str] = field(default_factory=list)
    
    # User context
    appropriate_for_general_audience: bool = True
    appropriate_for_domain_expert: bool = True
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EvidenceUsefulnessRanking:
    """Ranks evidence by usefulness for decision-making."""
    ranking_id: str
    claim_being_evaluated: str
    evidence_set: list[dict]  # [{id, text, source}]
    
    # Ranked evidence
    ranked_evidence: list[dict] = field(default_factory=list)  # [{id, usefulness_score, rank}]
    
    # Why useful
    usefulness_factors: dict = field(default_factory=dict)  # {evidence_id: [factors]}
    
    # Coverage analysis
    evidence_covers_all_aspects: bool = False
    gaps_in_evidence: list[str] = field(default_factory=list)
    
    # Decision support
    sufficient_for_decision: bool = False
    confidence_in_answer: float = 0.5  # 0-1
    need_additional_evidence: bool = True
    
    # Recommendations
    recommended_additional_sources: list[str] = field(default_factory=list)
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class CitationQualityAnalyzer:
    """Comprehensive citation quality analysis."""
    
    def __init__(self):
        self.relevance_analyses: list[RelevanceAnalysis] = []
        self.evidence_summaries: list[InlineEvidenceSummary] = []
        self.readability_scores: list[CitationReadabilityScore] = []
        self.usefulness_rankings: list[EvidenceUsefulnessRanking] = []
    
    def analyze_relevance(
        self,
        claim: str,
        citation: str,
        citation_source: str = "Unknown",
    ) -> RelevanceAnalysis:
        """Analyze how relevant citation is to claim."""
        
        analysis_id = f"rel_{len(self.relevance_analyses) + 1:04d}"
        
        # Extract concepts
        claim_concepts = self._extract_concepts(claim)
        citation_concepts = self._extract_concepts(citation)
        
        # Calculate overlap
        shared_concepts = list(set(claim_concepts) & set(citation_concepts))
        overlap_pct = (
            len(shared_concepts) / max(len(claim_concepts), 1) * 100
        )
        
        # Calculate relevance score
        relevance_score = overlap_pct / 100.0
        
        # Adjust for semantic relevance
        if self._has_semantic_connection(claim, citation):
            relevance_score = min(relevance_score + 0.15, 1.0)
        
        # Determine level
        relevance_level = self._determine_relevance_level(relevance_score)
        
        # Identify gaps
        gaps = self._identify_relevance_gaps(claim_concepts, shared_concepts)
        
        # Check for misinterpretation potential
        potential_misinterpretation = None
        if relevance_score > 0.4 and relevance_score < 0.7:
            potential_misinterpretation = self._check_misinterpretation_risk(
                claim, citation
            )
        
        analysis = RelevanceAnalysis(
            citation_id=analysis_id,
            claim_text=claim[:150],
            citation_text=citation[:150],
            citation_source=citation_source,
            relevance_score=relevance_score,
            relevance_level=relevance_level,
            relevance_explanation=self._explain_relevance(relevance_score),
            shared_concepts=shared_concepts,
            concept_overlap_pct=overlap_pct,
            relevance_gaps=gaps,
            potential_misinterpretation=potential_misinterpretation,
        )
        
        self.relevance_analyses.append(analysis)
        return analysis
    
    def generate_evidence_summary(
        self,
        evidence_text: str,
        source: str = "Unknown",
    ) -> InlineEvidenceSummary:
        """Generate inline summary of what evidence claims."""
        
        summary_id = f"evid_{len(self.evidence_summaries) + 1:04d}"
        
        # Extract key claims
        key_claims = self._extract_key_claims(evidence_text)
        
        # Extract quantified findings
        quantified = self._extract_quantified_findings(evidence_text)
        
        # Identify caveats
        caveats = self._extract_caveats_and_limitations(evidence_text)
        
        # Extract confidence language
        confidence_terms = self._extract_confidence_language(evidence_text)
        
        # Generate summaries
        one_liner = self._generate_one_liner(evidence_text, key_claims)
        main_takeaway = self._generate_main_takeaway(key_claims, quantified)
        
        summary = InlineEvidenceSummary(
            evidence_id=summary_id,
            source=source,
            full_text=evidence_text[:300],
            key_claims=key_claims,
            quantified_findings=quantified,
            caveats_and_limitations=caveats,
            one_sentence_summary=one_liner,
            main_takeaway=main_takeaway,
            confidence_language=confidence_terms,
        )
        
        self.evidence_summaries.append(summary)
        return summary
    
    def score_readability(
        self,
        citation_text: str,
        citation_source: str = "Unknown",
        target_audience: str = "general",
    ) -> CitationReadabilityScore:
        """Score how readable a citation is."""
        
        score_id = f"read_{len(self.readability_scores) + 1:04d}"
        
        # Analyze readability factors
        jargon_score = self._calculate_jargon_density(citation_text)
        sentence_complexity = self._calculate_sentence_complexity(citation_text)
        paragraph_clarity = self._calculate_paragraph_clarity(citation_text)
        
        # Determine reading level
        reading_level, reading_level_score = self._determine_reading_level(
            citation_text, jargon_score, sentence_complexity
        )
        
        # Calculate overall readability
        readability_score = (
            (1 - jargon_score) * 0.3
            + (1 - sentence_complexity) * 0.4
            + paragraph_clarity * 0.3
        )
        
        # Determine readability level
        readability_level = self._determine_readability_level(readability_score)
        
        # Identify accessibility issues
        accessibility_issues = []
        if jargon_score > 0.6:
            accessibility_issues.append("High technical jargon density")
        if sentence_complexity > 0.6:
            accessibility_issues.append("Complex sentence structure")
        
        # Identify improvements
        improvements = self._suggest_readability_improvements(
            citation_text, accessibility_issues
        )
        
        score = CitationReadabilityScore(
            citation_id=score_id,
            citation_text=citation_text[:150],
            source=citation_source,
            reading_level=reading_level,
            reading_level_score=reading_level_score,
            jargon_density=jargon_score,
            sentence_complexity=sentence_complexity,
            paragraph_clarity=paragraph_clarity,
            readability_score=readability_score,
            readability_level=readability_level,
            accessibility_issues=accessibility_issues,
            improvement_suggestions=improvements,
            appropriate_for_general_audience=readability_score > 0.6,
            appropriate_for_domain_expert=True,
        )
        
        self.readability_scores.append(score)
        return score
    
    def rank_evidence_by_usefulness(
        self,
        claim: str,
        evidence_set: list[dict],  # [{id, text, source}]
    ) -> EvidenceUsefulnessRanking:
        """Rank evidence by usefulness for decision-making."""
        
        ranking_id = f"rank_{len(self.usefulness_rankings) + 1:04d}"
        
        ranked_evidence = []
        
        for evidence in evidence_set:
            usefulness_score = self._calculate_usefulness_score(
                claim, evidence["text"]
            )
            
            ranked_evidence.append({
                "id": evidence.get("id"),
                "usefulness_score": usefulness_score,
                "source": evidence.get("source"),
            })
            
            # Identify factors
            factors = self._identify_usefulness_factors(claim, evidence["text"])
        
        # Sort by usefulness
        ranked_evidence.sort(
            key=lambda x: x["usefulness_score"], reverse=True
        )
        
        # Add ranks
        for i, evidence in enumerate(ranked_evidence):
            evidence["rank"] = i + 1
        
        # Analyze coverage
        coverage_good = len(ranked_evidence) > 2 and ranked_evidence[0][
            "usefulness_score"
        ] > 0.7
        
        # Identify gaps
        gaps = self._identify_evidence_gaps(claim, evidence_set)
        
        ranking = EvidenceUsefulnessRanking(
            ranking_id=ranking_id,
            claim_being_evaluated=claim[:150],
            evidence_set=evidence_set,
            ranked_evidence=ranked_evidence,
            evidence_covers_all_aspects=coverage_good,
            gaps_in_evidence=gaps,
            sufficient_for_decision=coverage_good and len(ranked_evidence) >= 3,
            confidence_in_answer=0.8 if coverage_good else 0.4,
            need_additional_evidence=not coverage_good,
        )
        
        self.usefulness_rankings.append(ranking)
        return ranking
    
    # Helper methods
    def _extract_concepts(self, text: str) -> list[str]:
        """Extract key concepts from text."""
        words = re.findall(r'\b\w+\b', text.lower())
        stop_words = {"the", "a", "an", "and", "or", "is", "are", "be", "to", "of"}
        return [w for w in words if w not in stop_words and len(w) > 3]
    
    def _has_semantic_connection(self, claim: str, citation: str) -> bool:
        """Check if there's semantic connection beyond word overlap."""
        # Simple heuristic: check if they discuss similar entities
        return any(word in citation.lower() for word in claim.lower().split() if len(word) > 5)
    
    def _determine_relevance_level(self, score: float) -> str:
        """Determine relevance level from score."""
        if score < 0.2:
            return "not_relevant"
        elif score < 0.4:
            return "weakly_relevant"
        elif score < 0.6:
            return "moderately_relevant"
        elif score < 0.8:
            return "highly_relevant"
        else:
            return "directly_proves"
    
    def _identify_relevance_gaps(
        self, claim_concepts: list[str], shared_concepts: list[str]
    ) -> list[str]:
        """Identify unshared concepts."""
        return list(set(claim_concepts) - set(shared_concepts))
    
    def _check_misinterpretation_risk(
        self, claim: str, citation: str
    ) -> Optional[str]:
        """Check if citation could be misinterpreted."""
        # Simple heuristic
        if len(claim) > len(citation) * 2:
            return "Citation may not fully support claim"
        return None
    
    def _explain_relevance(self, score: float) -> str:
        """Explain relevance score."""
        if score > 0.8:
            return "Citation directly supports claim"
        elif score > 0.6:
            return "Citation provides good support with minor gaps"
        elif score > 0.4:
            return "Citation provides partial support"
        else:
            return "Citation provides minimal support"
    
    def _extract_key_claims(self, text: str) -> list[str]:
        """Extract key claims from evidence."""
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences[:3] if s.strip()]
    
    def _extract_quantified_findings(self, text: str) -> dict:
        """Extract quantified findings like percentages, counts."""
        findings = {}
        
        # Look for percentages
        percentages = re.findall(r'(\d+\.?\d*)\s*%', text)
        if percentages:
            findings["percentages"] = percentages
        
        # Look for numbers
        numbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', text)
        if numbers:
            findings["numbers"] = numbers[:3]
        
        return findings
    
    def _extract_caveats_and_limitations(self, text: str) -> list[str]:
        """Extract caveats and limitations mentioned."""
        caveat_patterns = [
            r'however,\s*([^.]+)',
            r'but\s+([^.]+)',
            r'limited.*?by\s+([^.]+)',
            r'note\s+that\s+([^.]+)',
        ]
        
        caveats = []
        for pattern in caveat_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            caveats.extend(matches)
        
        return caveats[:3]
    
    def _extract_confidence_language(self, text: str) -> list[str]:
        """Extract confidence language."""
        terms = ['may', 'might', 'likely', 'could', 'probably', 'suggests', 'indicates']
        found = [t for t in terms if t in text.lower()]
        return found
    
    def _generate_one_liner(
        self, text: str, key_claims: list[str]
    ) -> str:
        """Generate one-line summary."""
        if key_claims:
            return key_claims[0][:80]
        return text[:80]
    
    def _generate_main_takeaway(
        self, key_claims: list[str], quantified: dict
    ) -> str:
        """Generate main takeaway."""
        if quantified.get('percentages'):
            return f"Key finding: {quantified['percentages'][0]}% {key_claims[0]
            if key_claims else 'mentioned'}"
        return key_claims[0] if key_claims else ""
    
    def _calculate_jargon_density(self, text: str) -> float:
        """Calculate technical jargon density."""
        technical_words = [
            'methodology', 'parameter', 'algorithm', 'optimization',
            'correlation', 'statistical', 'hypothesis', 'efficacy'
        ]
        word_count = len(re.findall(r'\b\w+\b', text))
        jargon_count = sum(1 for word in technical_words if word in text.lower())
        
        return jargon_count / max(word_count, 1)
    
    def _calculate_sentence_complexity(self, text: str) -> float:
        """Calculate sentence complexity (normalized)."""
        sentences = re.split(r'[.!?]+', text)
        if not sentences:
            return 0.0
        
        avg_words = sum(
            len(re.findall(r'\b\w+\b', s)) for s in sentences
        ) / len(sentences)
        
        # Normalize: assume average sentence is ~15 words
        return min(avg_words / 20.0, 1.0)
    
    def _calculate_paragraph_clarity(self, text: str) -> float:
        """Calculate logical clarity."""
        # Simple heuristic: check for coherence signals
        clarity_signals = ['therefore', 'because', 'as a result', 'similarly']
        signal_count = sum(1 for signal in clarity_signals if signal in text.lower())
        
        return min(signal_count * 0.2, 1.0)
    
    def _determine_reading_level(
        self, text: str, jargon: float, complexity: float
    ) -> tuple[str, float]:
        """Determine reading level and score."""
        combined_score = (1 - jargon) * 0.4 + (1 - complexity) * 0.6
        
        if combined_score > 0.8:
            return "elementary", combined_score
        elif combined_score > 0.65:
            return "high_school", combined_score
        elif combined_score > 0.45:
            return "college", combined_score
        else:
            return "expert", combined_score
    
    def _determine_readability_level(self, score: float) -> str:
        """Determine readability level from score."""
        if score > 0.8:
            return "very_easy"
        elif score > 0.65:
            return "easy"
        elif score > 0.45:
            return "moderate"
        elif score > 0.25:
            return "difficult"
        else:
            return "incomprehensible"
    
    def _suggest_readability_improvements(
        self, text: str, issues: list[str]
    ) -> list[str]:
        """Suggest readability improvements."""
        suggestions = []
        
        if any("jargon" in issue.lower() for issue in issues):
            suggestions.append("Add plain-language explanations")
        if any("Complex" in issue for issue in issues):
            suggestions.append("Break into shorter sentences")
        
        suggestions.append("Add visual formatting")
        return suggestions
    
    def _calculate_usefulness_score(self, claim: str, evidence: str) -> float:
        """Calculate how useful evidence is for the claim."""
        relevance = len(set(claim.split()) & set(evidence.split())) / max(
            len(set(claim.split())), 1
        )
        
        # Boost if evidence has quantified findings
        boost = 0.15 if re.search(r'\d+', evidence) else 0.0
        
        return min(relevance + boost, 1.0)
    
    def _identify_usefulness_factors(self, claim: str, evidence: str) -> list[str]:
        """Identify factors making evidence useful."""
        factors = []
        
        if len(evidence) > 100:
            factors.append("Detailed explanation")
        if re.search(r'\d+', evidence):
            factors.append("Contains quantified data")
        if "because" in evidence.lower():
            factors.append("Provides reasoning")
        
        return factors
    
    def _identify_evidence_gaps(
        self, claim: str, evidence_set: list[dict]
    ) -> list[str]:
        """Identify gaps in evidence coverage."""
        gaps = []
        
        if len(evidence_set) < 3:
            gaps.append("Limited number of sources")
        
        sources = set(e.get("source", "") for e in evidence_set)
        if len(sources) == 1:
            gaps.append("All evidence from single source")
        
        return gaps
    
    def export_analyses(self, output_file: Path) -> None:
        """Export all analyses to JSON."""
        export_data = {
            "relevance_analyses": [asdict(a) for a in self.relevance_analyses],
            "evidence_summaries": [asdict(s) for s in self.evidence_summaries],
            "readability_scores": [asdict(s) for s in self.readability_scores],
            "usefulness_rankings": [asdict(r) for r in self.usefulness_rankings],
            "export_time": datetime.now().isoformat(),
        }
        
        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2)
    
    def get_quality_summary(self) -> dict:
        """Get overall quality summary."""
        avg_relevance = (
            sum(a.relevance_score for a in self.relevance_analyses)
            / len(self.relevance_analyses)
            if self.relevance_analyses
            else 0
        )
        
        avg_readability = (
            sum(s.readability_score for s in self.readability_scores)
            / len(self.readability_scores)
            if self.readability_scores
            else 0
        )
        
        sufficient_evidence_pct = (
            sum(
                1
                for r in self.usefulness_rankings
                if r.sufficient_for_decision
            )
            / len(self.usefulness_rankings)
            * 100
            if self.usefulness_rankings
            else 0
        )
        
        return {
            "total_relevance_analyses": len(self.relevance_analyses),
            "average_relevance_score": avg_relevance,
            "total_readability_analyses": len(self.readability_scores),
            "average_readability_score": avg_readability,
            "total_usefulness_rankings": len(self.usefulness_rankings),
            "sufficient_evidence_pct": sufficient_evidence_pct,
            "overall_citation_quality_score": (avg_relevance + avg_readability) / 2,
        }


if __name__ == "__main__":
    # Demo
    analyzer = CitationQualityAnalyzer()
    
    # Analyze relevance
    analyzer.analyze_relevance(
        claim="COVID-19 vaccines are effective at reducing severe illness",
        citation="Studies show vaccines reduce hospitalization by 90%",
        citation_source="CDC Study",
    )
    
    # Generate evidence summary
    analyzer.generate_evidence_summary(
        evidence_text="The study found that 95% of vaccinated individuals had no hospitalization.",
        source="Medical Journal",
    )
    
    # Score readability
    analyzer.score_readability(
        citation_text="The epidemiological analysis demonstrated statistically significant reduction in viral transmission.",
        citation_source="Research Paper",
    )
    
    # Rank evidence
    analyzer.rank_evidence_by_usefulness(
        claim="Should I take this medication?",
        evidence_set=[
            {"id": "1", "text": "Clinical trials show 75% effectiveness", "source": "FDA"},
            {"id": "2", "text": "Side effects are rare", "source": "Pharma Co"},
        ],
    )
    
    # Print summary
    summary = analyzer.get_quality_summary()
    print(json.dumps(summary, indent=2))
