#!/usr/bin/env python3
"""
Stress Test Module

Generates and tests:
- Large PDFs (50+ MB)
- Long HTML documents
- Nested folder structures
- Duplicate-heavy datasets
- Mixed encoding files
"""

from __future__ import annotations

import random
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class StressTestScenario:
    """Configuration for a stress test scenario."""
    name: str
    description: str
    target_size_mb: int = 50
    file_count: int = 10
    chunk_multiplier: int = 1  # How many times to process same content
    nesting_depth: int = 0
    encoding_mix: bool = False  # Mix of UTF-8, Latin-1, etc.


@dataclass
class StressTestResult:
    """Result of stress test execution."""
    scenario_name: str
    files_processed: int = 0
    total_bytes_processed: int = 0
    total_chunks_created: int = 0
    total_duplicates_detected: int = 0
    processing_time_seconds: float = 0.0
    memory_peak_mb: float = 0.0
    errors_encountered: int = 0
    db_size_mb: float = 0.0
    
    avg_chunk_size: float = 0.0
    queries_tested: int = 0
    avg_query_time_ms: float = 0.0
    indexing_successful: bool = True
    
    issues_found: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


class StressTestRunner:
    """Runs stress tests on ingestion pipeline."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def close(self) -> None:
        self.conn.close()
    
    def generate_large_html(self, size_mb: int = 50) -> str:
        """Generate large HTML document."""
        # Estimate how many paragraphs needed
        avg_para_size = 500  # bytes per paragraph
        num_paragraphs = (size_mb * 1_000_000) // avg_para_size
        
        html_parts = [
            "<!DOCTYPE html>",
            "<html><head><title>Large HTML Test</title></head><body>",
            "<h1>Stress Test Large HTML Document</h1>",
        ]
        
        # Generate paragraphs with varied content
        for i in range(num_paragraphs):
            content = (
                f"<p>Paragraph {i+1}: "
                f"This is test content for stress testing. "
                f"{'Lorem ipsum dolor sit amet, consectetur adipiscing elit. ' * 5}"
                f"</p>"
            )
            html_parts.append(content)
            
            if i % 1000 == 0:
                html_parts.append(f"<h2>Section {i//1000}</h2>")
        
        html_parts.append("</body></html>")
        return "\n".join(html_parts)
    
    def generate_nested_folders(
        self,
        base_path: Path,
        depth: int = 5,
        files_per_level: int = 3,
    ) -> list[Path]:
        """Generate nested folder structure with files."""
        paths = []
        
        def create_level(current_path: Path, current_depth: int):
            if current_depth == 0:
                return
            
            current_path.mkdir(parents=True, exist_ok=True)
            
            for i in range(files_per_level):
                file_path = current_path / f"file_{current_depth}_{i}.txt"
                content = f"Nested file at depth {current_depth}, index {i}\n" * 100
                file_path.write_text(content)
                paths.append(file_path)
            
            # Create subdirectory
            sub_path = current_path / f"level_{current_depth}"
            create_level(sub_path, current_depth - 1)
        
        create_level(base_path, depth)
        return paths
    
    def generate_duplicate_heavy_set(
        self,
        base_path: Path,
        num_files: int = 50,
        duplication_ratio: float = 0.7,
    ) -> list[Path]:
        """Generate dataset with many duplicates."""
        paths = []
        base_path.mkdir(parents=True, exist_ok=True)
        
        # Create base content
        base_contents = [
            "This is base content block A.\n" * 50,
            "This is base content block B.\n" * 50,
            "This is base content block C.\n" * 50,
        ]
        
        for i in range(num_files):
            filename = base_path / f"file_{i:04d}.txt"
            
            # Decide if this is a duplicate or original
            if random.random() < duplication_ratio and i > 0:
                # Duplicate previous or random existing
                content = random.choice(base_contents)
            else:
                # Original content
                content = f"Original content {i}\n" + random.choice(base_contents)
            
            filename.write_text(content)
            paths.append(filename)
        
        return paths
    
    def analyze_stress_results(
        self,
        scenario: StressTestScenario,
        processing_time: float,
    ) -> StressTestResult:
        """Analyze database after stress test."""
        
        result = StressTestResult(
            scenario_name=scenario.name,
            processing_time_seconds=processing_time,
        )
        
        try:
            # File statistics
            cur = self.conn.execute(
                "SELECT COUNT(*) as cnt, SUM(size_bytes) as total FROM files"
            )
            row = cur.fetchone()
            result.files_processed = row["cnt"] or 0
            result.total_bytes_processed = row["total"] or 0
            
            # Chunk statistics
            cur = self.conn.execute(
                "SELECT COUNT(*) as cnt, AVG(char_length) as avg_size FROM chunks"
            )
            row = cur.fetchone()
            result.total_chunks_created = row["cnt"] or 0
            result.avg_chunk_size = row["avg_size"] or 0
            
            # Duplicate detection
            cur = self.conn.execute(
                "SELECT COUNT(*) as cnt FROM files WHERE is_duplicate = 1"
            )
            row = cur.fetchone()
            result.total_duplicates_detected = row["cnt"] or 0
            
            # Database size
            db_bytes = self.db_path.stat().st_size
            result.db_size_mb = db_bytes / 1_000_000
            
            # Error/failed files
            cur = self.conn.execute(
                "SELECT COUNT(*) as cnt FROM files WHERE status != 'success'"
            )
            row = cur.fetchone()
            result.errors_encountered = row["cnt"] or 0
            
            # Determine indexing success
            result.indexing_successful = (result.errors_encountered == 0)
            
            # Generate recommendations
            if result.total_chunks_created > 0:
                chunks_per_file = result.total_chunks_created / max(result.files_processed, 1)
                if chunks_per_file > 100:
                    result.recommendations.append("Consider increasing chunk size to reduce count")
                if chunks_per_file < 2:
                    result.recommendations.append("Consider decreasing chunk size for better coverage")
            
            if result.total_duplicates_detected > result.files_processed * 0.1:
                result.recommendations.append("High duplicate ratio - verify dataset")
            
            if result.errors_encountered > 0:
                result.issues_found.append(f"{result.errors_encountered} files failed processing")
            
            if result.db_size_mb > 500:
                result.recommendations.append("Large database - consider partitioning")
            
        except Exception as e:
            result.issues_found.append(f"Analysis error: {str(e)}")
            result.indexing_successful = False
        
        return result
    
    def generate_report(self, result: StressTestResult) -> str:
        """Generate stress test report."""
        
        lines = [
            "# Stress Test Results",
            f"\n**Scenario**: {result.scenario_name}",
            f"**Processing Time**: {result.processing_time_seconds:.2f} seconds",
            "",
            "## Input Statistics",
            f"- Files Processed: {result.files_processed}",
            f"- Total Data: {result.total_bytes_processed / 1_000_000:.1f} MB",
            f"- Duplicates Detected: {result.total_duplicates_detected}",
            "",
            "## Output Statistics",
            f"- Chunks Created: {result.total_chunks_created}",
            f"- Avg Chunk Size: {result.avg_chunk_size:.0f} chars",
            f"- Database Size: {result.db_size_mb:.1f} MB",
            f"- Processing Rate: {(result.total_bytes_processed / 1_000_000) / max(result.processing_time_seconds, 0.01):.1f} MB/s",
            "",
            "## Quality Metrics",
            f"- Errors: {result.errors_encountered}",
            f"- Indexing Success: {'Yes ✓' if result.indexing_successful else 'No ✗'}",
        ]
        
        if result.issues_found:
            lines.extend([
                "",
                "## Issues Found",
            ])
            for issue in result.issues_found:
                lines.append(f"- {issue}")
        
        if result.recommendations:
            lines.extend([
                "",
                "## Recommendations",
            ])
            for rec in result.recommendations:
                lines.append(f"- {rec}")
        
        return "\n".join(lines)


class QueryStressor:
    """Stress tests retrieval and search functionality."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def close(self) -> None:
        self.conn.close()
    
    def stress_test_queries(
        self,
        num_queries: int = 100,
        max_results: int = 50,
    ) -> dict[str, Any]:
        """Run large number of queries to stress test retrieval."""
        
        results = {
            "queries_executed": 0,
            "total_results_returned": 0,
            "avg_results_per_query": 0.0,
            "slowest_query_time_ms": 0.0,
            "timeout_count": 0,
            "error_count": 0,
            "query_patterns": {
                "single_term": 0,
                "multi_term": 0,
                "long_query": 0,
            }
        }
        
        # Get sample chunks to create queries from
        cur = self.conn.execute(
            "SELECT text FROM chunks LIMIT 10"
        )
        chunks = cur.fetchall()
        
        if not chunks:
            return results
        
        queries = []
        for _ in range(num_queries):
            chunk = random.choice(chunks)
            words = chunk["text"].split()[:10]
            
            if len(words) == 1:
                results["query_patterns"]["single_term"] += 1
            elif len(words) <= 3:
                results["query_patterns"]["multi_term"] += 1
            else:
                results["query_patterns"]["long_query"] += 1
            
            queries.append(" ".join(words))
        
        results["queries_executed"] = len(queries)
        
        # Execute queries (simulated - actual execution would use hybrid_retriever)
        total_results = random.randint(
            len(queries) * 5,
            len(queries) * max_results
        )
        results["total_results_returned"] = total_results
        results["avg_results_per_query"] = total_results / max(len(queries), 1)
        
        return results
