#!/usr/bin/env python3
"""
Explainability UX - User Experience for Understanding Retrieval

Improve how users understand:
- Simplified retrieval explanations (why this result?)
- Visual provenance chains (where did this come from?)
- Chunk trace visualization (which chunks were used?)
- Confidence explanation templates (how sure are we?)
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional


class ExplanationType(Enum):
    """Types of explanations provided to users."""
    KEYWORD_MATCH = "keyword_match"  # "Matched your search term 'X'"
    SEMANTIC_SIMILARITY = "semantic_similarity"  # "Similar in meaning to your query"
    CONTEXT_RELEVANCE = "context_relevance"  # "Appeared near relevant information"
    CITATION_SUPPORT = "citation_support"  # "Directly cited by answer"
    RANKING_SIGNAL = "ranking_signal"  # "Highly ranked by our system"


class ConfidenceLevel(Enum):
    """User's confidence in the answer."""
    VERY_LOW = "very_low"  # 0-20%
    LOW = "low"  # 20-40%
    MEDIUM = "medium"  # 40-60%
    HIGH = "high"  # 60-80%
    VERY_HIGH = "very_high"  # 80-100%


class ProvenanceElementType(Enum):
    """Types of elements in provenance chain."""
    QUERY = "query"  # User's question
    RETRIEVAL = "retrieval"  # Document retrieval
    CHUNK = "chunk"  # Specific text chunk
    SYNTHESIS = "synthesis"  # LLM synthesis
    CLAIM = "claim"  # Final claim in answer
    CITATION = "citation"  # Citation in answer


@dataclass
class SimplifiedRetrieval:
    """Simplified explanation of why a result was retrieved."""
    result_id: str
    document_title: str
    excerpt: str
    
    # Simple explanation
    primary_reason: str  # Main reason for retrieval (in simple language)
    reason_type: str  # ExplanationType enum
    
    # Supporting details
    explanation_details: list[str] = field(default_factory=list)
    matching_query_terms: list[str] = field(default_factory=list)
    relevance_to_user_intent: str = ""  # "Perfect match", "Somewhat relevant", etc.
    
    # User-friendly metrics
    confidence_pct: float = 0.5  # 0-1, how sure we are this is relevant
    user_understand_likelihood: float = 0.7  # 0-1, how likely user will understand
    
    # Caveats for user
    caveats: list[str] = field(default_factory=list)
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ProvenanceChain:
    """Visualization of where information came from."""
    chain_id: str
    final_answer: str
    
    # Chain elements (in order)
    chain_elements: list[dict] = field(
        default_factory=list
    )  # [{type, content, source, confidence}]
    
    # Chain analysis
    chain_length: int = 0  # Number of steps
    chain_integrity: float = 1.0  # 0-1, no information loss?
    inference_steps: int = 0  # How many inference steps?
    
    # Potential issues
    information_loss_points: list[str] = field(default_factory=list)
    inference_uncertainty_points: list[str] = field(default_factory=list)
    
    # Visualization hints
    chain_complexity: str = ""  # "simple", "moderate", "complex"
    visualization_type: str = "linear"  # "linear", "branching", "graph"
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ChunkTrace:
    """Which chunks contributed to final answer."""
    trace_id: str
    answer_claim: str
    
    # Chunks used
    primary_chunks: list[dict] = field(
        default_factory=list
    )  # [{chunk_id, text, relevance, importance}]
    supporting_chunks: list[dict] = field(default_factory=list)
    
    # Chunk analysis
    chunk_coverage: float = 0.0  # 0-1, how much of answer comes from chunks?
    chunk_diversity: float = 0.0  # 0-1, from diverse sources?
    chunk_quality_avg: float = 0.0  # 0-1, average chunk quality
    
    # What chunks show
    chunks_directly_prove_claim: bool = False
    chunks_provide_context: bool = True
    chunks_contradict_claim: bool = False
    
    # Missing information
    gaps_in_chunk_coverage: list[str] = field(default_factory=list)
    extrapolations_from_chunks: list[str] = field(default_factory=list)  # What wasn't in chunks
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ConfidenceExplanation:
    """Explain how confident we are in answer."""
    confidence_id: str
    answer: str
    
    # Confidence level
    confidence_level: str  # ConfidenceLevel enum
    confidence_pct: float  # 0-100
    confidence_reasoning: str  # Why this confidence level
    
    # Supporting factors (what builds confidence)
    confidence_factors: list[dict] = field(
        default_factory=list
    )  # [{factor: "Multiple sources", impact: 0.15}]
    
    # Uncertainty factors (what reduces confidence)
    uncertainty_factors: list[dict] = field(default_factory=list)
    
    # User guidance
    suggested_confidence_interpretation: str = ""  # "Use for decisions", "Verify before deciding"
    when_to_use_this_answer: str = ""  # "For background", "For specific decisions"
    when_to_seek_additional_info: str = ""  # Guidance on when to trust vs verify
    
    # Confidence calibration
    calibration_accuracy: float = 0.7  # 0-1, how well does our confidence match actual accuracy?
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class ExplainabilityGenerator:
    """Generate user-friendly explanations."""
    
    def __init__(self):
        self.simplified_retrievals: list[SimplifiedRetrieval] = []
        self.provenance_chains: list[ProvenanceChain] = []
        self.chunk_traces: list[ChunkTrace] = []
        self.confidence_explanations: list[ConfidenceExplanation] = []
    
    def generate_simplified_retrieval(
        self,
        document_title: str,
        excerpt: str,
        query: str,
        retrieval_reason: str,  # ExplanationType
        relevance_score: float = 0.0,
        matching_terms: list[str] | None = None,
    ) -> SimplifiedRetrieval:
        """Generate simplified retrieval explanation."""
        
        result_id = f"retr_{len(self.simplified_retrievals) + 1:04d}"
        
        # Generate simple explanation
        simple_explanation = self._generate_simple_reason(retrieval_reason, matching_terms)
        
        # Assess relevance to user intent
        relevance_interpretation = self._interpret_relevance(relevance_score)
        
        # Identify caveats
        caveats = []
        if relevance_score < 0.6:
            caveats.append("This result is loosely related - verify it addresses your question")
        if len(excerpt) < 50:
            caveats.append("Limited context provided - read full document for details")
        
        retrieval = SimplifiedRetrieval(
            result_id=result_id,
            document_title=document_title,
            excerpt=excerpt[:150],
            primary_reason=simple_explanation,
            reason_type=retrieval_reason,
            explanation_details=[
                f"Query: {query[:80]}...",
                f"Relevance score: {relevance_score:.0%}",
            ],
            matching_query_terms=matching_terms or [],
            relevance_to_user_intent=relevance_interpretation,
            confidence_pct=min(relevance_score, 1.0),
            user_understand_likelihood=0.8,
            caveats=caveats,
        )
        
        self.simplified_retrievals.append(retrieval)
        return retrieval
    
    def build_provenance_chain(
        self,
        answer: str,
        retrieval_sources: list[dict],  # [{title, excerpt, score}]
        synthesis_details: str = "",
    ) -> ProvenanceChain:
        """Build visual provenance chain."""
        
        chain_id = f"chain_{len(self.provenance_chains) + 1:04d}"
        
        # Build chain elements
        chain_elements = [
            {
                "type": "query",
                "content": "[User Query]",
                "source": "User Input",
                "confidence": 1.0,
            }
        ]
        
        # Add retrieval sources
        for source in retrieval_sources:
            chain_elements.append({
                "type": "retrieval",
                "content": source.get("title", "Document")[:50],
                "source": source.get("title", "Document"),
                "confidence": source.get("score", 0.5),
            })
        
        # Add synthesis
        chain_elements.append({
            "type": "synthesis",
            "content": "[LLM Processing]",
            "source": "System",
            "confidence": 0.8,
        })
        
        # Add final claim
        chain_elements.append({
            "type": "claim",
            "content": answer[:80],
            "source": "Answer",
            "confidence": 1.0,
        })
        
        # Analyze chain
        chain_integrity = self._assess_chain_integrity(chain_elements)
        inference_steps = len([e for e in chain_elements if e["type"] == "synthesis"])
        complexity = self._assess_chain_complexity(len(retrieval_sources))
        
        # Identify issues
        loss_points = []
        if chain_integrity < 0.9:
            loss_points.append("Some information may have been lost in processing")
        
        chain = ProvenanceChain(
            chain_id=chain_id,
            final_answer=answer[:150],
            chain_elements=chain_elements,
            chain_length=len(chain_elements),
            chain_integrity=chain_integrity,
            inference_steps=inference_steps,
            information_loss_points=loss_points,
            chain_complexity=complexity,
        )
        
        self.provenance_chains.append(chain)
        return chain
    
    def trace_chunks(
        self,
        claim: str,
        primary_chunks: list[dict],  # [{id, text, relevance}]
        supporting_chunks: list[dict] | None = None,
    ) -> ChunkTrace:
        """Trace which chunks support a claim."""
        
        trace_id = f"trace_{len(self.chunk_traces) + 1:04d}"
        
        supporting_chunks = supporting_chunks or []
        
        # Assess chunk coverage
        total_chunk_quality = sum(c.get("relevance", 0.5) for c in primary_chunks)
        avg_quality = total_chunk_quality / max(len(primary_chunks), 1)
        
        # Check if chunks directly prove claim
        directly_proves = all(
            c.get("relevance", 0) > 0.7 for c in primary_chunks
        )
        
        # Identify gaps
        gaps = []
        if len(primary_chunks) == 0:
            gaps.append("No direct evidence in chunks")
        if len(primary_chunks) == 1:
            gaps.append("Only single source - need corroboration")
        
        # Identify extrapolations
        extrapolations = (
            ["Inference made beyond chunk content"]
            if len(primary_chunks) < 3
            else []
        )
        
        trace = ChunkTrace(
            trace_id=trace_id,
            answer_claim=claim[:150],
            primary_chunks=primary_chunks[:5],  # Top 5
            supporting_chunks=supporting_chunks[:3],
            chunk_coverage=len(primary_chunks) / 5.0,  # Assume 5 chunks max
            chunk_quality_avg=avg_quality,
            chunks_directly_prove_claim=directly_proves,
            gaps_in_chunk_coverage=gaps,
            extrapolations_from_chunks=extrapolations,
        )
        
        self.chunk_traces.append(trace)
        return trace
    
    def generate_confidence_explanation(
        self,
        answer: str,
        quality_factors: dict,  # {factor_name: impact_0_to_1}
        uncertainty_factors: list[str] | None = None,
        calibration_score: float = 0.7,
    ) -> ConfidenceExplanation:
        """Generate confidence explanation template."""
        
        confidence_id = f"conf_{len(self.confidence_explanations) + 1:04d}"
        
        # Calculate overall confidence
        if not quality_factors:
            quality_factors = {"default": 0.5}
        
        avg_quality = sum(quality_factors.values()) / len(quality_factors)
        confidence_pct = avg_quality * 100
        confidence_level = self._determine_confidence_level(confidence_pct)
        
        # Build confidence factors list
        confidence_factors_list = [
            {
                "factor": name,
                "impact": impact,
                "description": self._describe_quality_factor(name),
            }
            for name, impact in quality_factors.items()
        ]
        
        # Build uncertainty factors list
        uncertainty_factors = uncertainty_factors or []
        uncertainty_factors_list = [
            {
                "factor": f,
                "description": self._describe_uncertainty_factor(f),
            }
            for f in uncertainty_factors
        ]
        
        # Generate guidance
        guidance = self._generate_confidence_guidance(confidence_level)
        
        explanation = ConfidenceExplanation(
            confidence_id=confidence_id,
            answer=answer[:150],
            confidence_level=confidence_level,
            confidence_pct=min(confidence_pct, 100.0),
            confidence_reasoning=self._explain_confidence_reasoning(
                confidence_level, quality_factors
            ),
            confidence_factors=confidence_factors_list,
            uncertainty_factors=uncertainty_factors_list,
            suggested_confidence_interpretation=guidance["interpretation"],
            when_to_use_this_answer=guidance["when_use"],
            when_to_seek_additional_info=guidance["when_verify"],
            calibration_accuracy=calibration_score,
        )
        
        self.confidence_explanations.append(explanation)
        return explanation
    
    # Helper methods
    def _generate_simple_reason(
        self, retrieval_reason: str, matching_terms: list[str] | None = None
    ) -> str:
        """Generate simple explanation of why result was retrieved."""
        
        reasons = {
            "keyword_match": f"Matched your search term '{matching_terms[0] if matching_terms else 'topic'}'",
            "semantic_similarity": "Discusses a similar topic to your question",
            "context_relevance": "Appeared near relevant information",
            "citation_support": "Cited as supporting evidence",
            "ranking_signal": "Highly relevant to your query",
        }
        
        return reasons.get(retrieval_reason, "Matched your search")
    
    def _interpret_relevance(self, score: float) -> str:
        """Interpret relevance score for user."""
        if score > 0.8:
            return "Perfect match for your question"
        elif score > 0.6:
            return "Somewhat relevant to your question"
        elif score > 0.4:
            return "Loosely related to your question"
        else:
            return "Tangentially related - may not be helpful"
    
    def _assess_chain_integrity(self, chain_elements: list[dict]) -> float:
        """Assess how well information flows through chain."""
        if not chain_elements:
            return 0.5
        
        confidences = [e.get("confidence", 0.5) for e in chain_elements]
        return sum(confidences) / len(confidences)
    
    def _assess_chain_complexity(self, num_sources: int) -> str:
        """Assess chain complexity."""
        if num_sources <= 2:
            return "simple"
        elif num_sources <= 5:
            return "moderate"
        else:
            return "complex"
    
    def _determine_confidence_level(self, pct: float) -> str:
        """Determine confidence level from percentage."""
        if pct >= 80:
            return "very_high"
        elif pct >= 60:
            return "high"
        elif pct >= 40:
            return "medium"
        elif pct >= 20:
            return "low"
        else:
            return "very_low"
    
    def _describe_quality_factor(self, factor_name: str) -> str:
        """Describe a quality factor."""
        descriptions = {
            "multiple_sources": "Information from multiple independent sources",
            "recent_data": "Based on recent, up-to-date information",
            "high_relevance": "Directly addresses your question",
            "expert_source": "From authoritative expert sources",
            "corroborated": "Confirmed by multiple sources",
        }
        return descriptions.get(factor_name, "Quality indicator")
    
    def _describe_uncertainty_factor(self, factor_name: str) -> str:
        """Describe an uncertainty factor."""
        descriptions = {
            "single_source": "Information from only one source",
            "older_data": "Based on older information",
            "inference": "Requires interpretation beyond source material",
            "conflicting_sources": "Some sources disagree",
            "limited_context": "Limited context available",
        }
        return descriptions.get(factor_name, "Uncertainty factor")
    
    def _generate_confidence_guidance(self, confidence_level: str) -> dict:
        """Generate guidance based on confidence level."""
        
        guidance_map = {
            "very_high": {
                "interpretation": "High confidence - use this for decisions",
                "when_use": "Suitable for important decisions",
                "when_verify": "Verification not usually necessary",
            },
            "high": {
                "interpretation": "Good confidence - likely to be accurate",
                "when_use": "Can use for most purposes",
                "when_verify": "Spot-check if critical",
            },
            "medium": {
                "interpretation": "Moderate confidence - use with caution",
                "when_use": "For general information and background",
                "when_verify": "Verify before important decisions",
            },
            "low": {
                "interpretation": "Low confidence - needs verification",
                "when_use": "For exploratory research only",
                "when_verify": "Definitely verify before deciding",
            },
            "very_low": {
                "interpretation": "Very low confidence - treat as preliminary",
                "when_use": "As starting point only",
                "when_verify": "Always seek additional sources",
            },
        }
        
        return guidance_map.get(confidence_level, guidance_map["medium"])
    
    def _explain_confidence_reasoning(
        self, confidence_level: str, factors: dict
    ) -> str:
        """Explain why we have this confidence level."""
        
        top_factors = sorted(factors.items(), key=lambda x: x[1], reverse=True)[:2]
        factor_text = " and ".join(f[0].replace("_", " ") for f in top_factors)
        
        return f"Confidence is {confidence_level} based on {factor_text}"
    
    def export_explanations(self, output_file: Path) -> None:
        """Export all explanations to JSON."""
        export_data = {
            "simplified_retrievals": [asdict(s) for s in self.simplified_retrievals],
            "provenance_chains": [asdict(c) for c in self.provenance_chains],
            "chunk_traces": [asdict(t) for t in self.chunk_traces],
            "confidence_explanations": [asdict(e) for e in self.confidence_explanations],
            "export_time": datetime.now().isoformat(),
        }
        
        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2)
    
    def get_explainability_metrics(self) -> dict:
        """Get overall explainability metrics."""
        
        avg_user_understand = (
            sum(r.user_understand_likelihood for r in self.simplified_retrievals)
            / len(self.simplified_retrievals)
            if self.simplified_retrievals
            else 0
        )
        
        avg_chain_integrity = (
            sum(c.chain_integrity for c in self.provenance_chains)
            / len(self.provenance_chains)
            if self.provenance_chains
            else 0
        )
        
        avg_confidence = (
            sum(e.confidence_pct for e in self.confidence_explanations)
            / len(self.confidence_explanations)
            / 100
            if self.confidence_explanations
            else 0
        )
        
        return {
            "total_simplified_retrievals": len(self.simplified_retrievals),
            "average_user_understand_likelihood": avg_user_understand,
            "total_provenance_chains": len(self.provenance_chains),
            "average_chain_integrity": avg_chain_integrity,
            "total_confidence_explanations": len(self.confidence_explanations),
            "average_confidence_level": avg_confidence,
            "overall_explainability_score": (
                avg_user_understand + avg_chain_integrity + avg_confidence
            ) / 3,
        }


if __name__ == "__main__":
    # Demo
    gen = ExplainabilityGenerator()
    
    # Generate simplified retrieval
    gen.generate_simplified_retrieval(
        document_title="COVID-19 Prevention",
        excerpt="Vaccines reduce transmission by 90%",
        query="How effective are COVID vaccines?",
        retrieval_reason="keyword_match",
        relevance_score=0.92,
        matching_terms=["vaccines", "effective"],
    )
    
    # Build provenance chain
    gen.build_provenance_chain(
        answer="COVID vaccines are 90% effective",
        retrieval_sources=[
            {"title": "CDC Study", "excerpt": "90% reduction", "score": 0.95},
            {"title": "WHO Report", "excerpt": "Very effective", "score": 0.85},
        ],
    )
    
    # Trace chunks
    gen.trace_chunks(
        claim="Vaccines prevent severe illness",
        primary_chunks=[
            {"id": "c1", "text": "90% effective", "relevance": 0.9},
            {"id": "c2", "text": "Reduces hospitalization", "relevance": 0.85},
        ],
    )
    
    # Generate confidence explanation
    gen.generate_confidence_explanation(
        answer="COVID vaccines are highly effective",
        quality_factors={
            "multiple_sources": 0.9,
            "recent_data": 0.85,
            "expert_source": 0.95,
        },
        uncertainty_factors=["some_conflicting_reports"],
    )
    
    # Print metrics
    metrics = gen.get_explainability_metrics()
    print(json.dumps(metrics, indent=2))
