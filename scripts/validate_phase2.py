#!/usr/bin/env python3
"""
Phase 2 Institutional Validation Test Suite

Validates:
- Thai language support
- Stress test scenarios
- Context injection workflow
- RAE legacy HTML connector
- Comprehensive reporting
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any


def validate_thai_module() -> dict[str, Any]:
    """Validate Thai language validation module."""
    
    result = {
        "module": "thai_validation",
        "status": "not_run",
        "tests": {},
        "errors": [],
    }
    
    try:
        from scripts.thai_validation import (
            ThaiCharacterMetrics,
            ThaiChunkMetrics,
            ThaiLanguageValidator,
            ThaiRetrievalMetrics,
        )
        
        # Test character metrics
        metrics = ThaiCharacterMetrics(total_chars=100, thai_chars=80)
        assert metrics.thai_percentage == 80.0
        result["tests"]["character_metrics"] = "pass"
        
        # Test chunk metrics
        chunk = ThaiChunkMetrics(
            chunk_id=1,
            filename="test.txt",
            text="สวัสดี",  # Thai "hello"
            char_length=6,
            char_metrics=metrics,
        )
        assert chunk.thai_quality >= 0.0
        result["tests"]["chunk_metrics"] = "pass"
        
        # Test language validator
        db_path = Path("output/index.db")
        if db_path.exists():
            validator = ThaiLanguageValidator(db_path)
            analysis = validator.analyze_thai_content()
            validator.close()
            
            assert "total_chunks" in analysis
            result["tests"]["validator"] = "pass"
        else:
            result["tests"]["validator"] = "skip"
        
        result["status"] = "pass"
        
    except ImportError as e:
        result["errors"].append(f"Import error: {str(e)}")
        result["status"] = "fail"
    except Exception as e:
        result["errors"].append(f"Test error: {str(e)}")
        result["status"] = "fail"
    
    return result


def validate_stress_tests_module() -> dict[str, Any]:
    """Validate stress tests module."""
    
    result = {
        "module": "stress_tests",
        "status": "not_run",
        "tests": {},
        "errors": [],
    }
    
    try:
        from scripts.stress_tests import (
            StressTestResult,
            StressTestRunner,
            StressTestScenario,
            QueryStressor,
        )
        
        # Test scenario creation
        scenario = StressTestScenario(
            name="test",
            description="Test scenario",
            target_size_mb=50,
        )
        assert scenario.name == "test"
        result["tests"]["scenario_creation"] = "pass"
        
        # Test result generation
        test_result = StressTestResult(scenario_name="test")
        assert test_result.scenario_name == "test"
        result["tests"]["result_generation"] = "pass"
        
        # Test HTML generation
        runner = StressTestRunner(Path("output/index.db"))
        html = runner.generate_large_html(size_mb=1)
        assert "<html>" in html.lower()
        assert len(html) > 10000
        result["tests"]["html_generation"] = "pass"
        runner.close()
        
        result["status"] = "pass"
        
    except ImportError as e:
        result["errors"].append(f"Import error: {str(e)}")
        result["status"] = "fail"
    except Exception as e:
        result["errors"].append(f"Test error: {str(e)}")
        result["status"] = "fail"
    
    return result


def validate_context_injection_module() -> dict[str, Any]:
    """Validate context injection workflow module."""
    
    result = {
        "module": "context_injection",
        "status": "not_run",
        "tests": {},
        "errors": [],
    }
    
    try:
        from scripts.context_injection import (
            ContextInjectionConfig,
            ContextInjectionWorkflow,
            AgentPromptBuilder,
        )
        
        # Test config
        config = ContextInjectionConfig(
            llm_model="gpt-4",
            max_context_tokens=4000,
        )
        assert config.max_context_tokens == 4000
        result["tests"]["config_creation"] = "pass"
        
        # Test workflow
        workflow = ContextInjectionWorkflow(
            Path("output/index.db"),
            config,
        )
        
        # Simulate context pack
        context_pack = workflow._build_context_pack("test query", [])
        assert "tokens_used" in context_pack
        result["tests"]["workflow_context_pack"] = "pass"
        
        # Test prompt generation
        sys_prompt, user_prompt = workflow._generate_prompts("test query", context_pack)
        assert len(sys_prompt) > 0
        assert len(user_prompt) > 0
        result["tests"]["prompt_generation"] = "pass"
        
        # Test agent prompt builder
        builder = AgentPromptBuilder(config)
        agent_prompt = builder.build_agent_system_prompt(
            "Test Agent",
            [],
            ["capability1", "capability2"],
        )
        assert "Test Agent" in agent_prompt
        result["tests"]["agent_prompt"] = "pass"
        
        result["status"] = "pass"
        
    except ImportError as e:
        result["errors"].append(f"Import error: {str(e)}")
        result["status"] = "fail"
    except Exception as e:
        result["errors"].append(f"Test error: {str(e)}")
        result["status"] = "fail"
    
    return result


def validate_rae_connector_module() -> dict[str, Any]:
    """Validate RAE HTML connector module."""
    
    result = {
        "module": "rae_connector",
        "status": "not_run",
        "tests": {},
        "errors": [],
    }
    
    try:
        from scripts.rae_connector import (
            RAEHTMLConnector,
            RAEHTMLDocument,
            RAEMetadata,
        )
        
        # Test metadata
        metadata = RAEMetadata(
            source_server="test-server",
            export_reason="Recovery",
        )
        assert metadata.source_server == "test-server"
        result["tests"]["metadata_creation"] = "pass"
        
        # Test HTML document
        doc = RAEHTMLDocument(filename="test.html")
        assert doc.filename == "test.html"
        result["tests"]["document_creation"] = "pass"
        
        # Test connector
        connector = RAEHTMLConnector()
        
        # Test RAE detection
        rae_html = "<!-- RAE Export --><html></html>"
        is_rae = connector.detect_rae_format(rae_html)
        assert is_rae is True
        result["tests"]["rae_detection"] = "pass"
        
        # Test metadata extraction
        metadata = connector.extract_metadata(rae_html)
        assert metadata is not None
        result["tests"]["metadata_extraction"] = "pass"
        
        # Test text extraction
        test_html = "<html><body><p>Test content</p></body></html>"
        text = connector.extract_text_from_rae(test_html)
        assert "Test content" in text
        result["tests"]["text_extraction"] = "pass"
        
        result["status"] = "pass"
        
    except ImportError as e:
        result["errors"].append(f"Import error: {str(e)}")
        result["status"] = "fail"
    except Exception as e:
        result["errors"].append(f"Test error: {str(e)}")
        result["status"] = "fail"
    
    return result


def run_all_validations() -> dict[str, Any]:
    """Run all Phase 2 module validations."""
    
    print("=" * 60)
    print("Phase 2 Institutional Validation Test Suite")
    print("=" * 60)
    
    all_results = {
        "start_time": time.time(),
        "tests": {},
        "summary": {
            "total_modules": 0,
            "passed_modules": 0,
            "failed_modules": 0,
            "skipped_tests": 0,
        }
    }
    
    modules_to_test = [
        ("Thai Language Validation", validate_thai_module),
        ("Stress Tests", validate_stress_tests_module),
        ("Context Injection", validate_context_injection_module),
        ("RAE Connector", validate_rae_connector_module),
    ]
    
    for module_name, validate_func in modules_to_test:
        print(f"\n📋 Testing {module_name}...")
        
        result = validate_func()
        all_results["tests"][module_name] = result
        all_results["summary"]["total_modules"] += 1
        
        if result["status"] == "pass":
            all_results["summary"]["passed_modules"] += 1
            print(f"   ✅ PASS")
            for test_name, test_result in result["tests"].items():
                if test_result == "pass":
                    print(f"      ✓ {test_name}")
                elif test_result == "skip":
                    print(f"      ⊘ {test_name} (skipped)")
                    all_results["summary"]["skipped_tests"] += 1
        elif result["status"] == "fail":
            all_results["summary"]["failed_modules"] += 1
            print(f"   ❌ FAIL")
            for error in result["errors"]:
                print(f"      ✗ {error}")
        else:
            print(f"   ⊘ NOT RUN")
    
    all_results["end_time"] = time.time()
    all_results["duration_seconds"] = all_results["end_time"] - all_results["start_time"]
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total Modules: {all_results['summary']['total_modules']}")
    print(f"Passed: {all_results['summary']['passed_modules']}")
    print(f"Failed: {all_results['summary']['failed_modules']}")
    print(f"Duration: {all_results['duration_seconds']:.2f}s")
    
    # Save results
    output_file = Path("logs/phase2_validation.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w") as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n📄 Results saved to {output_file}")
    
    return all_results


if __name__ == "__main__":
    results = run_all_validations()
    
    # Exit with appropriate code
    if results["summary"]["failed_modules"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)
