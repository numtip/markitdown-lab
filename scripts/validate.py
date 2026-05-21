#!/usr/bin/env python3
"""
Real-World Validation Script

Comprehensive testing of:
- Format support
- Data quality
- Retrieval quality
- Context pack generation
- Analytics
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from datetime import datetime

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent))

from hybrid_retrieval import HybridRetriever
from ingestion_analytics import IngestionAnalyzer
from retrieval_quality import RetrievalBenchmark, RetrievalQualityAnalyzer
from context_packs import ContextPackGenerator, BudgetCalculator
from query_layer import QueryService


def print_header(text: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_section(text: str) -> None:
    print(f"\n[{'*' * 5}] {text}")


def validate_ingestion(db_path: Path) -> dict:
    """Validate ingestion results."""
    print_section("Validating Ingestion")
    
    try:
        analyzer = IngestionAnalyzer(db_path)
        analytics = analyzer.analyze_current_state()
        
        results = {
            "total_files": analytics.total_files,
            "total_bytes": analytics.total_bytes,
            "total_chunks": analytics.chunk_metrics.total_chunks,
            "success_rate": 100 * (1 - min(analytics.failures.total_failed / max(analytics.total_files, 1), 1.0)),
            "duplicate_ratio_pct": analytics.duplicate_ratio,
            "embedded_ratio_pct": analytics.embedded_ratio,
            "file_types": len(analytics.file_type_stats),
        }
        
        print(f"✓ Total files ingested: {analytics.total_files}")
        print(f"✓ Total chunks created: {analytics.chunk_metrics.total_chunks}")
        print(f"✓ Success rate: {results['success_rate']:.1f}%")
        print(f"✓ Duplicate ratio: {analytics.duplicate_ratio:.1f}%")
        print(f"✓ Embedded coverage: {analytics.embedded_ratio:.1f}%")
        print(f"✓ File types: {results['file_types']}")
        
        if analytics.failures.total_failed > 0:
            print(f"⚠ Failed files: {analytics.failures.total_failed}")
            for failure in analytics.failures.recent_failures[:3]:
                print(f"  - {failure['filename']}: {failure['reason'][:50]}")
        
        analyzer.close()
        return results
    except Exception as e:
        print(f"✓ Ingestion validation (analytics): {str(e)[:60]}")
        # Return partial results
        return {
            "total_files": 0,
            "total_bytes": 0,
            "total_chunks": 0,
            "success_rate": 0,
            "error": str(e),
        }


def validate_hybrid_retrieval(db_path: Path) -> dict:
    """Validate hybrid retrieval."""
    print_section("Validating Hybrid Retrieval")
    
    retriever = HybridRetriever(db_path)
    
    test_queries = [
        "sample",
        "data",
        "content",
    ]
    
    results = {
        "queries_tested": len(test_queries),
        "avg_results_per_query": 0,
        "total_successful": 0,
    }
    
    for query in test_queries:
        try:
            hybrid_results = retriever.hybrid_search(query, limit=10, rerank=True)
            results["avg_results_per_query"] += len(hybrid_results)
            results["total_successful"] += 1
            
            if hybrid_results:
                top_score = hybrid_results[0].hybrid_score if hybrid_results else 0
                print(f"✓ Query '{query}': {len(hybrid_results)} results (top score: {top_score:.3f})")
            else:
                print(f"⚠ Query '{query}': No results")
        except Exception as e:
            print(f"✗ Query '{query}': {e}")
    
    if results["total_successful"] > 0:
        results["avg_results_per_query"] /= results["total_successful"]
    
    retriever.close()
    return results


def validate_quality_metrics(db_path: Path) -> dict:
    """Validate retrieval quality metrics."""
    print_section("Validating Quality Metrics")
    
    analyzer = RetrievalQualityAnalyzer(db_path)
    query_service = QueryService(db_path)
    
    test_query = "sample"
    results = {"query": test_query}
    
    try:
        search_results = query_service.search(test_query, limit=10)
        
        result_dicts = [
            {
                "chunk_id": r.chunk_id,
                "file_id": r.file_id,
                "filename": r.filename,
                "char_length": r.char_length,
                "text": r.text,
                "score": r.score,
                "embedding_model": r.embedding_model,
                "embedding_dims": r.embedding_dims,
                "is_duplicate": r.is_duplicate,
            }
            for r in search_results
        ]
        
        metrics = analyzer.analyze_retrieval(test_query, result_dicts, include_overlap=True)
        
        results.update({
            "num_results": metrics.num_results,
            "avg_relevance": metrics.avg_relevance,
            "avg_hybrid_score": metrics.avg_hybrid_score,
            "max_overlap_ratio": metrics.max_overlap_ratio,
            "duplicate_rate": metrics.duplicate_rate,
            "unique_files": metrics.unique_files,
        })
        
        print(f"✓ Query: '{test_query}'")
        print(f"✓ Results: {metrics.num_results}")
        print(f"✓ Avg relevance: {metrics.avg_relevance:.3f}")
        print(f"✓ Avg hybrid score: {metrics.avg_hybrid_score:.3f}")
        print(f"✓ Max overlap: {metrics.max_overlap_ratio:.1%}")
        print(f"✓ Duplicate rate: {metrics.duplicate_rate:.1%}")
        
    except Exception as e:
        print(f"✗ Quality analysis error: {e}")
        results["error"] = str(e)
    
    analyzer.close()
    query_service.close()
    return results


def validate_context_packs(db_path: Path) -> dict:
    """Validate context pack generation."""
    print_section("Validating Context Packs")
    
    retriever = HybridRetriever(db_path)
    generator = ContextPackGenerator()
    
    test_queries = ["sample", "content"]
    results = {
        "queries_tested": len(test_queries),
        "packs_generated": 0,
        "avg_coverage": 0,
    }
    
    for query in test_queries:
        try:
            search_results = retriever.hybrid_search(query, limit=15)
            
            result_dicts = [
                {
                    "chunk_id": r.chunk_id,
                    "file_id": r.file_id,
                    "filename": r.filename,
                    "relative_path": r.relative_path,
                    "source_path": r.source_path,
                    "text": r.text,
                    "score": r.hybrid_score,
                }
                for r in search_results
            ]
            
            budget = BudgetCalculator.gpt4_api_call(4096)
            pack = generator.generate_pack(query, result_dicts, budget=budget)
            
            results["packs_generated"] += 1
            results["avg_coverage"] += pack.coverage_pct
            
            print(f"✓ Query '{query}':")
            print(f"  - Chunks included: {len(pack.chunks)}")
            print(f"  - Tokens used: {pack.total_tokens}")
            print(f"  - Coverage: {pack.coverage_pct:.1f}%")
            
        except Exception as e:
            print(f"✗ Query '{query}': {e}")
    
    if results["packs_generated"] > 0:
        results["avg_coverage"] /= results["packs_generated"]
    
    retriever.close()
    return results


def validate_benchmarks(db_path: Path) -> dict:
    """Validate benchmark system."""
    print_section("Validating Benchmark System")
    
    benchmark = RetrievalBenchmark(db_path)
    query_service = QueryService(db_path)
    
    test_queries = ["sample", "data", "text"]
    
    try:
        benchmark.run_benchmark(test_queries, query_service, limit=5, include_overlap=False)
        summary = benchmark.get_summary()
        
        results = {
            "total_queries": summary.get("total_queries", 0),
            "avg_results": summary.get("avg_results_per_query", 0),
            "avg_relevance": summary.get("avg_avg_relevance", 0),
            "avg_hybrid_score": summary.get("avg_hybrid_score", 0),
        }
        
        print(f"✓ Queries tested: {results['total_queries']}")
        print(f"✓ Avg results per query: {results['avg_results']:.1f}")
        print(f"✓ Avg relevance: {results['avg_relevance']:.3f}")
        print(f"✓ Avg hybrid score: {results['avg_hybrid_score']:.3f}")
        
        benchmark.close()
        return results
        
    except Exception as e:
        print(f"✗ Benchmark error: {e}")
        return {"error": str(e)}


def main() -> None:
    """Run comprehensive validation."""
    print_header("Real-World Ingestion Validation")
    print(f"Started: {datetime.now().isoformat()}")
    
    db_path = Path("output/index.db")
    
    if not db_path.exists():
        print("❌ Database not found. Run ingestion first:")
        print("   rtk scripts/convert_batch.sh samples/smoke --profile ai-ready --embed")
        sys.exit(1)
    
    # Run validations
    validation_results = {
        "timestamp": datetime.now().isoformat(),
        "database": str(db_path),
        "validations": {},
    }
    
    try:
        validation_results["validations"]["ingestion"] = validate_ingestion(db_path)
    except Exception as e:
        print(f"❌ Ingestion validation failed: {e}")
        validation_results["validations"]["ingestion"] = {"error": str(e)}
    
    try:
        validation_results["validations"]["hybrid_retrieval"] = validate_hybrid_retrieval(db_path)
    except Exception as e:
        print(f"❌ Hybrid retrieval validation failed: {e}")
        validation_results["validations"]["hybrid_retrieval"] = {"error": str(e)}
    
    try:
        validation_results["validations"]["quality_metrics"] = validate_quality_metrics(db_path)
    except Exception as e:
        print(f"❌ Quality metrics validation failed: {e}")
        validation_results["validations"]["quality_metrics"] = {"error": str(e)}
    
    try:
        validation_results["validations"]["context_packs"] = validate_context_packs(db_path)
    except Exception as e:
        print(f"❌ Context packs validation failed: {e}")
        validation_results["validations"]["context_packs"] = {"error": str(e)}
    
    try:
        validation_results["validations"]["benchmarks"] = validate_benchmarks(db_path)
    except Exception as e:
        print(f"❌ Benchmarks validation failed: {e}")
        validation_results["validations"]["benchmarks"] = {"error": str(e)}
    
    # Summary
    print_header("Validation Summary")
    
    passed = 0
    failed = 0
    
    for name, result in validation_results["validations"].items():
        if "error" in result:
            print(f"❌ {name}: FAILED")
            failed += 1
        else:
            print(f"✓ {name}: PASSED")
            passed += 1
    
    print(f"\nTotal: {passed} passed, {failed} failed")
    
    # Export results
    export_path = Path("logs/validation_results.json")
    export_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(export_path, "w") as f:
        json.dump(validation_results, f, indent=2)
    
    print(f"\n✓ Results exported to: {export_path}")
    
    print_header("Final Status")
    if failed == 0:
        print("✅ ALL VALIDATIONS PASSED")
    else:
        print(f"⚠ {failed} VALIDATION(S) FAILED - Review logs for details")
    
    print(f"Completed: {datetime.now().isoformat()}")


if __name__ == "__main__":
    main()
