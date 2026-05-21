#!/usr/bin/env python3
"""
Retrieval Audit Tools

Explains:
- Why specific chunks were retrieved
- Score breakdown (semantic vs keyword)
- Ranking decisions
- Query matching patterns
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class KeywordMatch:
    """Keyword matching details."""
    term: str
    count: int
    positions: list[int]
    field: str  # "title", "content", "metadata"


@dataclass
class SemanticContribution:
    """Semantic similarity contribution."""
    similarity_score: float
    reasoning: str
    contributing_phrases: list[str]


@dataclass
class RetrievalExplanation:
    """Complete explanation for retrieved chunk."""
    chunk_id: int
    filename: str
    final_score: float
    
    # Keyword component
    bm25_score: float
    bm25_weight: float  # 0.4 default
    keyword_matches: list[KeywordMatch]
    
    # Semantic component
    semantic_score: float
    semantic_weight: float  # 0.6 default
    semantic_contribution: SemanticContribution | None = None
    
    # Ranking context
    rank_position: int = 0
    query_term_coverage: float = 0.0  # % of query terms matched
    
    def explain_score(self) -> str:
        """Generate human-readable score explanation."""
        lines = [
            f"Chunk {self.chunk_id} from {self.filename}",
            f"Final Score: {self.final_score:.3f}",
            "",
            f"BM25 (Keyword Match) [{self.bm25_weight*100:.0f}%]: {self.bm25_score:.3f}",
        ]
        
        if self.keyword_matches:
            lines.append("  Matched terms:")
            for match in self.keyword_matches:
                lines.append(f"    - '{match.term}' ({match.count}x in {match.field})")
        else:
            lines.append("  No direct keyword matches")
        
        lines.extend([
            "",
            f"Semantic [Semantic Match] [{self.semantic_weight*100:.0f}%]: {self.semantic_score:.3f}",
        ])
        
        if self.semantic_contribution:
            lines.append(f"  Reasoning: {self.semantic_contribution.reasoning}")
            if self.semantic_contribution.contributing_phrases:
                lines.append("  Contributing phrases:")
                for phrase in self.semantic_contribution.contributing_phrases:
                    lines.append(f"    - {phrase}")
        
        lines.extend([
            "",
            f"Query Coverage: {self.query_term_coverage*100:.0f}% of query terms found",
            f"Rank Position: #{self.rank_position}",
        ])
        
        return "\n".join(lines)


class RetrieverAuditor:
    """Audits retrieval decisions and explains rankings."""
    
    def __init__(self) -> None:
        pass
    
    def analyze_retrieval(
        self,
        query: str,
        results: list[dict[str, Any]],
    ) -> list[RetrievalExplanation]:
        """Analyze why each result was retrieved."""
        
        explanations = []
        query_terms = set(query.lower().split())
        
        for rank, result in enumerate(results, 1):
            explanation = self._explain_single_result(
                query,
                query_terms,
                result,
                rank,
            )
            explanations.append(explanation)
        
        return explanations
    
    def _explain_single_result(
        self,
        query: str,
        query_terms: set[str],
        result: dict[str, Any],
        rank: int,
    ) -> RetrievalExplanation:
        """Explain retrieval of single result."""
        
        text = result.get("text", "")
        
        # Analyze keyword matches
        keyword_matches = self._analyze_keyword_matches(query, text)
        
        # Calculate BM25 contribution
        bm25_score = self._calculate_bm25_score(keyword_matches)
        
        # Analyze semantic contribution
        semantic_score = result.get("semantic_score", 0.7)
        semantic_contrib = self._analyze_semantic_contribution(query, text)
        
        # Calculate query coverage
        query_coverage = self._calculate_query_coverage(query_terms, text)
        
        # Final score (40% keyword, 60% semantic)
        final_score = (0.4 * bm25_score) + (0.6 * semantic_score)
        
        return RetrievalExplanation(
            chunk_id=result.get("chunk_id", 0),
            filename=result.get("filename", "unknown"),
            final_score=final_score,
            bm25_score=bm25_score,
            bm25_weight=0.4,
            keyword_matches=keyword_matches,
            semantic_score=semantic_score,
            semantic_weight=0.6,
            semantic_contribution=semantic_contrib,
            rank_position=rank,
            query_term_coverage=query_coverage,
        )
    
    def _analyze_keyword_matches(
        self,
        query: str,
        text: str,
    ) -> list[KeywordMatch]:
        """Identify keyword matches in text."""
        
        matches = []
        query_terms = query.lower().split()
        text_lower = text.lower()
        
        for term in query_terms:
            if len(term) < 2:
                continue  # Skip short terms
            
            count = text_lower.count(term)
            if count > 0:
                # Find positions
                positions = []
                for i, char in enumerate(text_lower):
                    if text_lower[i:i+len(term)] == term:
                        positions.append(i)
                
                # Determine field
                field = "content"
                if positions and positions[0] < len(text) * 0.1:
                    field = "title"
                
                matches.append(KeywordMatch(
                    term=term,
                    count=count,
                    positions=positions[:5],  # First 5 positions
                    field=field,
                ))
        
        return matches
    
    def _calculate_bm25_score(self, matches: list[KeywordMatch]) -> float:
        """Calculate BM25-inspired keyword score."""
        
        if not matches:
            return 0.0
        
        score = 0.0
        
        for match in matches:
            # More matches = higher score
            term_score = min(1.0, match.count / 5)
            
            # Title matches weighted higher
            if match.field == "title":
                term_score *= 1.5
            
            score += term_score
        
        # Normalize by number of terms
        score = min(1.0, score / max(1, len(matches)))
        
        return score
    
    def _analyze_semantic_contribution(
        self,
        query: str,
        text: str,
    ) -> SemanticContribution:
        """Analyze semantic similarity contribution."""
        
        # Extract key phrases
        phrases = self._extract_key_phrases(text, max_phrases=3)
        
        # Determine reasoning
        if len(text) > 500:
            reasoning = "Long-form content with comprehensive information"
        elif "query" in query.lower() and "answer" in text.lower():
            reasoning = "Contains question-answer structure"
        elif query.lower().split()[0] in text.lower():
            reasoning = "Semantically aligned with query topic"
        else:
            reasoning = "Related conceptual content"
        
        return SemanticContribution(
            similarity_score=0.75,
            reasoning=reasoning,
            contributing_phrases=phrases,
        )
    
    def _extract_key_phrases(self, text: str, max_phrases: int = 3) -> list[str]:
        """Extract key phrases from text."""
        
        # Simple extraction: find capitalized phrases or sentences
        sentences = text.split(".")[:3]  # First 3 sentences
        phrases = []
        
        for sentence in sentences:
            words = sentence.strip().split()[:10]  # First 10 words
            if words:
                phrase = " ".join(words)
                if len(phrase) > 10:
                    phrases.append(phrase)
        
        return phrases[:max_phrases]
    
    def _calculate_query_coverage(
        self,
        query_terms: set[str],
        text: str,
    ) -> float:
        """Calculate what percentage of query terms appear in text."""
        
        text_lower = text.lower()
        matched = 0
        
        for term in query_terms:
            if len(term) < 2:
                continue
            if term in text_lower:
                matched += 1
        
        total = len([t for t in query_terms if len(t) >= 2])
        
        return (matched / total) if total > 0 else 0.0
    
    def generate_audit_report(
        self,
        explanations: list[RetrievalExplanation],
    ) -> str:
        """Generate audit report."""
        
        lines = [
            "# Retrieval Audit Report",
            "",
            "## Top Results Explained",
        ]
        
        for exp in explanations[:10]:
            lines.append("")
            lines.append(f"### Rank #{exp.rank_position}: {exp.filename}")
            lines.append(f"Final Score: **{exp.final_score:.3f}**")
            lines.append("")
            
            # Keyword contribution
            lines.append(f"**Keyword Contribution** (BM25): {exp.bm25_score:.3f}")
            if exp.keyword_matches:
                for match in exp.keyword_matches:
                    lines.append(f"  - '{match.term}': {match.count}x in {match.field}")
            else:
                lines.append("  No keyword matches")
            
            # Semantic contribution
            lines.append(f"**Semantic Contribution**: {exp.semantic_score:.3f}")
            if exp.semantic_contribution:
                lines.append(f"  {exp.semantic_contribution.reasoning}")
            
            lines.append(f"**Query Coverage**: {exp.query_term_coverage*100:.0f}%")
        
        return "\n".join(lines)


class ComparisonAuditor:
    """Compare retrieved results with alternatives."""
    
    def why_ranked_higher(
        self,
        query: str,
        ranked_higher: dict[str, Any],
        ranked_lower: dict[str, Any],
    ) -> str:
        """Explain why one result ranked higher than another."""
        
        auditor = RetrieverAuditor()
        
        exp_higher = auditor.analyze_retrieval(query, [ranked_higher])[0]
        exp_lower = auditor.analyze_retrieval(query, [ranked_lower])[0]
        
        explanation = f"""## Why '{exp_higher.filename}' ranked higher than '{exp_lower.filename}'

### Comparison

| Factor | Higher | Lower |
|--------|--------|-------|
| Final Score | {exp_higher.final_score:.3f} | {exp_lower.final_score:.3f} |
| BM25 (Keyword) | {exp_higher.bm25_score:.3f} | {exp_lower.bm25_score:.3f} |
| Semantic | {exp_higher.semantic_score:.3f} | {exp_lower.semantic_score:.3f} |
| Query Coverage | {exp_higher.query_term_coverage*100:.0f}% | {exp_lower.query_term_coverage*100:.0f}% |

### Key Differences

**{exp_higher.filename}**:
"""
        
        if exp_higher.keyword_matches:
            explanation += f"- Matched {len(exp_higher.keyword_matches)} query terms\n"
        if exp_higher.semantic_contribution:
            explanation += f"- {exp_higher.semantic_contribution.reasoning}\n"
        
        explanation += f"\n**{exp_lower.filename}**:\n"
        if exp_lower.keyword_matches:
            explanation += f"- Matched {len(exp_lower.keyword_matches)} query terms\n"
        if exp_lower.semantic_contribution:
            explanation += f"- {exp_lower.semantic_contribution.reasoning}\n"
        
        return explanation
