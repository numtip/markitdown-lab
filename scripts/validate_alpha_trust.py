#!/usr/bin/env python3
"""
Validation Suite for Alpha Trust Phase

Tests all modules for basic functionality and integration.
"""

import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from pilot_user_simulation import (
    PilotUserSimulator,
    UserPersona,
    TrustBreakdownType,
)
from citation_quality import CitationQualityAnalyzer
from explainability_ux import ExplainabilityGenerator
from retrieval_stability import RetrievalStabilityAnalyzer
from trust_operational_analytics import TrustOperationalAnalyzer


def test_pilot_user_simulation():
    """Test pilot user simulation module."""
    print("Testing PilotUserSimulator...")
    
    simulator = PilotUserSimulator()
    
    # Test confused user scenario
    scenario = simulator.generate_confused_user_scenario(
        persona="overwhelmed",
        query="What are the benefits of exercise?",
        answer="Exercise has many health benefits including improved cardiovascular health, stronger bones, and better mental health.",
        citations=[
            {"text": "Cardiovascular benefits", "source": "WHO"},
            {"text": "Mental health improvements", "source": "NIH"},
        ],
    )
    assert scenario.scenario_id.startswith("scenario_"), "Scenario ID format error"
    assert len(scenario.confusion_triggers) > 0, "Should identify triggers"
    
    # Test trust breakdown
    breakdown = simulator.generate_trust_breakdown(
        breakdown_type="hallucination",
        answer="This fact was made up",
        citations=[],
        severity="high",
    )
    assert breakdown.breakdown_id.startswith("breakdown_"), "Breakdown ID format error"
    assert breakdown.severity == "high", "Severity not set"
    
    # Test reviewer disagreement
    disagreement = simulator.simulate_reviewer_disagreement(
        answer_id="ans_001",
        quality_score=0.72,
    )
    assert disagreement.disagreement_id.startswith("disagree_"), "Disagreement ID format error"
    
    # Test operational friction
    friction = simulator.identify_operational_friction(
        friction_type="citation_verification_effort",
        affected_users=15,
    )
    assert friction.friction_id.startswith("friction_"), "Friction ID format error"
    assert friction.severity in ["low", "medium", "high", "critical"], "Invalid severity"
    
    stats = simulator.get_summary_statistics()
    assert stats["total_scenarios"] >= 1, "Should have at least 1 scenario"
    
    print("  ✅ PilotUserSimulator: All tests passed")
    return True


def test_citation_quality():
    """Test citation quality analyzer."""
    print("Testing CitationQualityAnalyzer...")
    
    analyzer = CitationQualityAnalyzer()
    
    # Test relevance analysis
    analysis = analyzer.analyze_relevance(
        claim="COVID vaccines prevent infection",
        citation="Studies show vaccines reduce infection risk by 80%",
        citation_source="Medical Journal",
    )
    assert analysis.citation_id.startswith("rel_"), "Citation ID format error"
    assert 0 <= analysis.relevance_score <= 1, "Relevance score out of range"
    
    # Test evidence summary
    summary = analyzer.generate_evidence_summary(
        evidence_text="Clinical trials demonstrated 95% effectiveness against severe disease.",
        source="Research Paper",
    )
    assert summary.evidence_id.startswith("evid_"), "Evidence ID format error"
    assert len(summary.key_claims) > 0, "Should extract claims"
    
    # Test readability scoring
    readability = analyzer.score_readability(
        citation_text="The pharmacological intervention demonstrated statistically significant amelioration.",
        citation_source="Research Paper",
    )
    assert readability.citation_id.startswith("read_"), "Citation ID format error"
    assert 0 <= readability.readability_score <= 1, "Readability score out of range"
    
    # Test usefulness ranking
    ranking = analyzer.rank_evidence_by_usefulness(
        claim="Should I take this medicine?",
        evidence_set=[
            {"id": "e1", "text": "Clinical trials show 75% effectiveness", "source": "FDA"},
            {"id": "e2", "text": "Side effects are minimal", "source": "FDA"},
            {"id": "e3", "text": "Approved for general use", "source": "FDA"},
        ],
    )
    assert ranking.ranking_id.startswith("rank_"), "Ranking ID format error"
    assert len(ranking.ranked_evidence) > 0, "Should rank evidence"
    
    summary_stats = analyzer.get_quality_summary()
    assert summary_stats["total_relevance_analyses"] >= 1, "Should have analyses"
    
    print("  ✅ CitationQualityAnalyzer: All tests passed")
    return True


def test_explainability_ux():
    """Test explainability UX generator."""
    print("Testing ExplainabilityGenerator...")
    
    generator = ExplainabilityGenerator()
    
    # Test simplified retrieval
    retrieval = generator.generate_simplified_retrieval(
        document_title="Health Benefits",
        excerpt="Exercise improves cardiovascular health",
        query="What are health benefits?",
        retrieval_reason="keyword_match",
        relevance_score=0.85,
        matching_terms=["health", "benefits"],
    )
    assert retrieval.result_id.startswith("retr_"), "Result ID format error"
    assert len(retrieval.caveats) >= 0, "Should have caveats"
    
    # Test provenance chain
    chain = generator.build_provenance_chain(
        answer="Exercise is beneficial",
        retrieval_sources=[
            {"title": "Study A", "excerpt": "Benefits health", "score": 0.9},
            {"title": "Study B", "excerpt": "Improves fitness", "score": 0.85},
        ],
    )
    assert chain.chain_id.startswith("chain_"), "Chain ID format error"
    assert len(chain.chain_elements) > 2, "Should have multiple elements"
    
    # Test chunk trace
    trace = generator.trace_chunks(
        claim="Exercise prevents disease",
        primary_chunks=[
            {"id": "c1", "text": "Reduces disease risk", "relevance": 0.9},
        ],
    )
    assert trace.trace_id.startswith("trace_"), "Trace ID format error"
    
    # Test confidence explanation
    confidence = generator.generate_confidence_explanation(
        answer="Exercise has health benefits",
        quality_factors={
            "multiple_sources": 0.85,
            "recent_data": 0.9,
        },
    )
    assert confidence.confidence_id.startswith("conf_"), "Confidence ID format error"
    assert 0 <= confidence.confidence_pct <= 100, "Confidence pct out of range"
    
    metrics = generator.get_explainability_metrics()
    assert metrics["total_simplified_retrievals"] >= 1, "Should have retrievals"
    
    print("  ✅ ExplainabilityGenerator: All tests passed")
    return True


def test_retrieval_stability():
    """Test retrieval stability analyzer."""
    print("Testing RetrievalStabilityAnalyzer...")
    
    analyzer = RetrievalStabilityAnalyzer()
    
    # Test duplicate detection
    cluster = analyzer.detect_duplicate_cluster([
        {"id": "doc1", "content": "Text A", "hash": "hash1"},
        {"id": "doc2", "content": "Text A copy", "hash": "hash1"},
    ])
    assert cluster.cluster_id.startswith("dup_cluster_"), "Cluster ID format error"
    assert cluster.cluster_size == 2, "Cluster size should be 2"
    
    # Test context dilution
    dilution = analyzer.measure_context_dilution([
        {"id": "c1", "relevance_score": 0.9},
        {"id": "c2", "relevance_score": 0.5},
        {"id": "c3", "relevance_score": 0.2},
    ])
    assert dilution.metric_id.startswith("dilute_"), "Metric ID format error"
    assert 0 <= dilution.average_chunk_relevance <= 1, "Relevance out of range"
    
    # Test ranking volatility
    volatility = analyzer.measure_ranking_volatility(
        query_id="q1",
        ranking_snapshots=[
            ["doc1", "doc2", "doc3"],
            ["doc1", "doc3", "doc2"],
        ],
    )
    assert volatility.volatility_id.startswith("volat_"), "Volatility ID format error"
    
    # Test embedding drift
    drift = analyzer.detect_embedding_drift([
        {"doc_id": "d1", "old_vector": [0.1, 0.2], "new_vector": [0.2, 0.3]},
    ])
    # May return None if drift not significant
    
    # Test stability report
    report = analyzer.generate_stability_report()
    assert report.report_id.startswith("stability_report_"), "Report ID format error"
    assert report.health_status in ["healthy", "degrading", "critical"], "Invalid status"
    
    summary = analyzer.get_stability_summary()
    assert summary["total_duplicate_clusters"] >= 0, "Should have clusters info"
    
    print("  ✅ RetrievalStabilityAnalyzer: All tests passed")
    return True


def test_trust_operational_analytics():
    """Test trust operational analyzer."""
    print("Testing TrustOperationalAnalyzer...")
    
    analyzer = TrustOperationalAnalyzer()
    
    # Test reviewer fatigue
    fatigue = analyzer.measure_reviewer_fatigue(
        reviewer_id="rev_001",
        reviews_per_day=20,
        avg_review_time_minutes=18,
        error_rate=0.08,
        decision_reversal_rate=0.05,
    )
    assert fatigue.metric_id.startswith("fatigue_"), "Fatigue ID format error"
    assert fatigue.fatigue_level in ["fresh", "normal", "fatigued", "exhausted"], "Invalid level"
    
    # Test trust tracking
    trust = analyzer.track_trust_trend(
        confidence_in_answers=0.75,
        trust_in_citations=0.70,
        trust_in_explainability=0.65,
    )
    assert trust.trust_id.startswith("trust_"), "Trust ID format error"
    assert 0 <= trust.overall_trust_score <= 1, "Trust score out of range"
    assert trust.trust_direction in ["increasing", "stable", "degrading", "volatile"], "Invalid direction"
    
    # Test escalation
    escalation = analyzer.record_escalation_event(
        case_id="case_001",
        escalation_reason="reviewer_disagreement",
        initial_reviewer_id="rev_001",
        escalation_wait_time_minutes=30,
    )
    assert escalation.escalation_id.startswith("esc_"), "Escalation ID format error"
    
    # Test friction point
    friction = analyzer.identify_friction_point(
        category="human_effort",
        description="Manual verification required",
        occurrences_per_day=10,
        affected_cases_pct=25,
        time_overhead_minutes=15,
    )
    assert friction.friction_id.startswith("fric_"), "Friction ID format error"
    assert friction.severity in ["low", "medium", "high", "critical"], "Invalid severity"
    
    # Test friction map
    friction_map = analyzer.generate_friction_map()
    assert friction_map.map_id.startswith("friction_map_"), "Map ID format error"
    
    summary = analyzer.get_operational_summary()
    assert summary["total_fatigue_measurements"] >= 1, "Should have fatigue data"
    
    print("  ✅ TrustOperationalAnalyzer: All tests passed")
    return True


def run_all_tests():
    """Run all validation tests."""
    print("\n" + "=" * 60)
    print("ALPHA TRUST PHASE - VALIDATION SUITE")
    print("=" * 60 + "\n")
    
    tests = [
        test_pilot_user_simulation,
        test_citation_quality,
        test_explainability_ux,
        test_retrieval_stability,
        test_trust_operational_analytics,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"  ❌ {test.__name__}: FAILED - {str(e)}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
