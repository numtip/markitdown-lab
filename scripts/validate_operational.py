#!/usr/bin/env python3
"""
Operational Integration Validation

Tests for Phase 3 operational modules:
- Human review workflow
- Grounded-answer pipeline
- Retrieval audit
- RAE pilot dataset
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ValidationResult:
    """Test result."""
    module: str
    test_name: str
    passed: bool
    duration_ms: float
    error: str = ""


class OperationalValidator:
    """Validates operational integration."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.results: list[ValidationResult] = []
    
    def validate_human_review(self) -> bool:
        """Validate human review workflow."""
        
        print("\n📋 Testing Human Review Workflow...")
        
        # Test 1: Module import
        start = time.time()
        try:
            from scripts.human_review import (
                ChunkReview,
                ReviewStatus,
                HumanReviewWorkflow,
                FlagType,
            )
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="human_review",
                test_name="Module import",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Module import (import time: {duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="human_review",
                test_name="Module import",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Module import: {e}")
            return False
        
        # Test 2: Class instantiation
        start = time.time()
        try:
            workflow = HumanReviewWorkflow(self.db_path)
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="human_review",
                test_name="Workflow instantiation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Workflow instantiation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="human_review",
                test_name="Workflow instantiation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Workflow instantiation: {e}")
            return False
        
        # Test 3: Review status enum
        start = time.time()
        try:
            assert hasattr(ReviewStatus, "PENDING")
            assert hasattr(ReviewStatus, "APPROVED")
            assert hasattr(ReviewStatus, "REJECTED")
            assert hasattr(ReviewStatus, "FLAGGED")
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="human_review",
                test_name="ReviewStatus enum",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ ReviewStatus enum validated ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="human_review",
                test_name="ReviewStatus enum",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ ReviewStatus enum: {e}")
            return False
        
        # Test 4: FlagType enum
        start = time.time()
        try:
            assert hasattr(FlagType, "SENSITIVE_DATA")
            assert hasattr(FlagType, "OCR_QUALITY")
            assert hasattr(FlagType, "TRUNCATION")
            assert hasattr(FlagType, "ENCODING")
            assert hasattr(FlagType, "DUPLICATE")
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="human_review",
                test_name="FlagType enum",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ FlagType enum validated ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="human_review",
                test_name="FlagType enum",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ FlagType enum: {e}")
            return False
        
        return True
    
    def validate_grounded_answer(self) -> bool:
        """Validate grounded-answer pipeline."""
        
        print("\n🤖 Testing Grounded-Answer Pipeline...")
        
        # Test 1: Module import
        start = time.time()
        try:
            from scripts.grounded_answer import (
                GroundedAnswerRequest,
                GroundedAnswerResult,
                GroundedAnswerPipeline,
                SourceAttribution,
            )
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Module import",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Module import ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Module import",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Module import: {e}")
            return False
        
        # Test 2: Request creation
        start = time.time()
        try:
            request = GroundedAnswerRequest(
                query="Test query",
                max_context_tokens=4000,
                llm_model="gpt-4",
            )
            assert request.query == "Test query"
            assert request.max_context_tokens == 4000
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Request creation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Request creation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Request creation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Request creation: {e}")
            return False
        
        # Test 3: Pipeline instantiation
        start = time.time()
        try:
            pipeline = GroundedAnswerPipeline(self.db_path)
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Pipeline instantiation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Pipeline instantiation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Pipeline instantiation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Pipeline instantiation: {e}")
            return False
        
        # Test 4: Source attribution
        start = time.time()
        try:
            source = SourceAttribution(
                chunk_id=1,
                filename="test.html",
                relevance_score=0.95,
                quote="test quote",
            )
            assert source.chunk_id == 1
            assert source.relevance_score == 0.95
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Source attribution",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Source attribution ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="grounded_answer",
                test_name="Source attribution",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Source attribution: {e}")
            return False
        
        return True
    
    def validate_retrieval_audit(self) -> bool:
        """Validate retrieval audit tools."""
        
        print("\n🔍 Testing Retrieval Audit...")
        
        # Test 1: Module import
        start = time.time()
        try:
            from scripts.retrieval_audit import (
                RetrieverAuditor,
                RetrievalExplanation,
                KeywordMatch,
            )
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="Module import",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Module import ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="Module import",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Module import: {e}")
            return False
        
        # Test 2: Auditor instantiation
        start = time.time()
        try:
            auditor = RetrieverAuditor(self.db_path)
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="Auditor instantiation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Auditor instantiation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="Auditor instantiation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Auditor instantiation: {e}")
            return False
        
        # Test 3: KeywordMatch creation
        start = time.time()
        try:
            match = KeywordMatch(
                term="service",
                count=3,
                positions=[10, 25, 100],
                field="title",
            )
            assert match.term == "service"
            assert match.count == 3
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="KeywordMatch creation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ KeywordMatch creation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="retrieval_audit",
                test_name="KeywordMatch creation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ KeywordMatch creation: {e}")
            return False
        
        return True
    
    def validate_rae_pilot(self) -> bool:
        """Validate RAE pilot dataset processor."""
        
        print("\n🧪 Testing RAE Pilot Dataset...")
        
        # Test 1: Module import
        start = time.time()
        try:
            from scripts.rae_pilot import (
                PilotScenario,
                PilotMetrics,
                PilotFinding,
                PilotDatasetProcessor,
            )
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Module import",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Module import ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Module import",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Module import: {e}")
            return False
        
        # Test 2: Scenario creation
        start = time.time()
        try:
            scenario = PilotScenario(
                name="test_scenario",
                description="Test scenario",
                file_count=10,
            )
            assert scenario.name == "test_scenario"
            assert scenario.file_count == 10
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Scenario creation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Scenario creation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Scenario creation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Scenario creation: {e}")
            return False
        
        # Test 3: Metrics creation
        start = time.time()
        try:
            metrics = PilotMetrics(
                scenario_name="test",
                files_processed=10,
                chunks_created=100,
                avg_quality_score=0.88,
            )
            assert metrics.files_processed == 10
            assert metrics.avg_quality_score == 0.88
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Metrics creation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Metrics creation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Metrics creation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Metrics creation: {e}")
            return False
        
        # Test 4: Processor instantiation
        start = time.time()
        try:
            processor = PilotDatasetProcessor(Path("/tmp"))
            duration = (time.time() - start) * 1000
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Processor instantiation",
                passed=True,
                duration_ms=duration,
            ))
            print(f"  ✓ Processor instantiation ({duration:.1f}ms)")
        except Exception as e:
            self.results.append(ValidationResult(
                module="rae_pilot",
                test_name="Processor instantiation",
                passed=False,
                duration_ms=0,
                error=str(e),
            ))
            print(f"  ✗ Processor instantiation: {e}")
            return False
        
        return True
    
    def validate_documentation(self) -> bool:
        """Validate documentation files."""
        
        print("\n📚 Validating Documentation...")
        
        docs = [
            "docs/HUMAN_REVIEW_WORKFLOW.md",
            "docs/GROUNDED_ANSWER_PIPELINE.md",
            "docs/RETRIEVAL_AUDIT.md",
        ]
        
        for doc_path in docs:
            start = time.time()
            doc_file = Path(doc_path)
            
            if doc_file.exists():
                content = doc_file.read_text()
                size_kb = len(content) / 1024
                
                # Validate content
                checks = [
                    ("Has title", "# " in content),
                    ("Has overview", "Overview" in content or "overview" in content),
                    ("Has usage examples", "Example" in content or "Usage" in content or "```" in content),
                ]
                
                all_passed = all(check[1] for check in checks)
                
                duration = (time.time() - start) * 1000
                self.results.append(ValidationResult(
                    module="documentation",
                    test_name=doc_path,
                    passed=all_passed,
                    duration_ms=duration,
                ))
                
                status = "✓" if all_passed else "✗"
                print(f"  {status} {doc_path} ({size_kb:.1f} KB)")
            else:
                duration = (time.time() - start) * 1000
                self.results.append(ValidationResult(
                    module="documentation",
                    test_name=doc_path,
                    passed=False,
                    duration_ms=duration,
                    error="File not found",
                ))
                print(f"  ✗ {doc_path} - NOT FOUND")
        
        return True
    
    def run_all_validations(self) -> bool:
        """Run all validation tests."""
        
        print("\n" + "="*60)
        print("🧪 OPERATIONAL INTEGRATION VALIDATION")
        print("="*60)
        
        all_passed = True
        
        all_passed &= self.validate_human_review()
        all_passed &= self.validate_grounded_answer()
        all_passed &= self.validate_retrieval_audit()
        all_passed &= self.validate_rae_pilot()
        all_passed &= self.validate_documentation()
        
        # Summary
        print("\n" + "="*60)
        print("📊 VALIDATION SUMMARY")
        print("="*60)
        
        passed = sum(1 for r in self.results if r.passed)
        total = len(self.results)
        
        print(f"\nTotal Tests: {total}")
        print(f"Passed: {passed} ✓")
        print(f"Failed: {total - passed} ✗")
        print(f"Pass Rate: {100 * passed / total:.1f}%")
        
        # Group by module
        by_module = {}
        for result in self.results:
            if result.module not in by_module:
                by_module[result.module] = []
            by_module[result.module].append(result)
        
        print("\nBy Module:")
        for module, results in sorted(by_module.items()):
            module_passed = sum(1 for r in results if r.passed)
            print(f"  {module}: {module_passed}/{len(results)}")
        
        # Failed tests
        failed = [r for r in self.results if not r.passed]
        if failed:
            print("\n⚠️  Failed Tests:")
            for result in failed:
                print(f"  - {result.module}: {result.test_name}")
                if result.error:
                    print(f"    Error: {result.error}")
        
        print("\n" + "="*60)
        
        return all_passed


def main() -> int:
    """Run validation."""
    
    db_path = Path("output/index.db")
    
    if not db_path.exists():
        print(f"❌ Database not found at {db_path}")
        print("Please run ingestion first")
        return 1
    
    validator = OperationalValidator(db_path)
    success = validator.run_all_validations()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
