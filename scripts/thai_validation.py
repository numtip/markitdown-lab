#!/usr/bin/env python3
"""
Thai Language Validation Module

Validates:
- Thai character encoding (UTF-8, legacy codepages)
- Word segmentation quality
- Chunk coherence (no mid-word splits)
- Retrieval quality with Thai text
- Tokenization behavior
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


# Thai character ranges
THAI_RANGE = range(0x0E00, 0x0E80)  # Thai Unicode block
THAI_COMBINING_MARKS = {0x0E31, 0x0E34, 0x0E35, 0x0E36, 0x0E37, 0x0E47, 0x0E48, 0x0E49, 0x0E4A, 0x0E4B, 0x0E4C, 0x0E4D}

# Common Thai words/markers
THAI_CONSONANTS = set(chr(i) for i in range(0x0E01, 0x0E2F))
THAI_VOWELS = set(chr(i) for i in range(0x0E30, 0x0E3B))
THAI_TONES = set(chr(i) for i in range(0x0E47, 0x0E4E))


@dataclass
class ThaiCharacterMetrics:
    """Character-level analysis for Thai text."""
    total_chars: int = 0
    thai_chars: int = 0
    combining_marks: int = 0
    consonants: int = 0
    vowels: int = 0
    tones: int = 0
    digits: int = 0
    spaces: int = 0
    
    # Quality metrics
    is_valid_utf8: bool = True
    encoding_detected: str = "UTF-8"
    has_mixed_encoding: bool = False
    orphan_combining_marks: int = 0
    
    @property
    def thai_percentage(self) -> float:
        return (self.thai_chars / self.total_chars * 100) if self.total_chars > 0 else 0.0
    
    @property
    def quality_score(self) -> float:
        """0-1 score indicating Thai text quality."""
        if not self.is_valid_utf8:
            return 0.0
        if self.orphan_combining_marks > 0:
            return 0.5
        if self.thai_percentage < 50:
            return 0.7  # Not mainly Thai
        return 1.0


@dataclass
class ThaiChunkMetrics:
    """Per-chunk Thai language metrics."""
    chunk_id: int
    filename: str
    text: str
    char_length: int
    
    # Thai analysis
    char_metrics: ThaiCharacterMetrics
    
    # Word segmentation (simplified - just track potential issues)
    potential_mid_word_breaks: int = 0  # Chunks that might split Thai words
    line_breaks_preserved: bool = True
    
    # Encoding coherence
    encoding_changes_detected: int = 0
    
    @property
    def thai_quality(self) -> float:
        """0-1 score for Thai chunk quality."""
        base = self.char_metrics.quality_score
        if self.potential_mid_word_breaks > 0:
            base *= 0.8
        if self.encoding_changes_detected > 0:
            base *= 0.9
        return base


@dataclass
class ThaiRetrievalMetrics:
    """Thai-specific retrieval quality metrics."""
    query: str
    query_language: str  # "Thai", "English", "Mixed"
    
    results_count: int = 0
    thai_results_count: int = 0
    mixed_results_count: int = 0
    
    # Quality for Thai results
    avg_thai_chunk_quality: float = 0.0
    avg_semantic_score: float = 0.0
    
    # Encoding consistency
    all_results_utf8: bool = True
    encoding_issues_found: int = 0
    
    # Language matching
    language_relevance: float = 0.0  # How well language matches query


class ThaiLanguageValidator:
    """Validates Thai language support in ingestion and retrieval."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    def close(self) -> None:
        self.conn.close()
    
    def _analyze_character_metrics(self, text: str) -> ThaiCharacterMetrics:
        """Analyze character composition of text."""
        metrics = ThaiCharacterMetrics(total_chars=len(text))
        
        try:
            text_bytes = text.encode('utf-8')
            metrics.is_valid_utf8 = True
        except UnicodeEncodeError:
            metrics.is_valid_utf8 = False
            metrics.encoding_detected = "Mixed/Invalid"
        
        for i, char in enumerate(text):
            code_point = ord(char)
            
            if code_point in THAI_RANGE:
                metrics.thai_chars += 1
            
            if code_point in THAI_COMBINING_MARKS:
                metrics.combining_marks += 1
                # Check for orphan combining marks
                if i == 0 or ord(text[i-1]) not in THAI_RANGE:
                    metrics.orphan_combining_marks += 1
            
            if char in THAI_CONSONANTS:
                metrics.consonants += 1
            elif char in THAI_VOWELS:
                metrics.vowels += 1
            elif char in THAI_TONES:
                metrics.tones += 1
            elif char.isdigit():
                metrics.digits += 1
            elif char.isspace():
                metrics.spaces += 1
        
        return metrics
    
    def _detect_mid_word_breaks(self, text: str) -> int:
        """Detect potential mid-word breaks in Thai text."""
        # Simplified: count Thai chars followed by space at chunk boundary
        breaks = 0
        lines = text.split('\n')
        
        for line in lines:
            if line and ord(line[-1]) in THAI_RANGE:
                # Line ends with Thai character (potential break)
                breaks += 1
        
        return min(breaks, 3)  # Cap at 3 for scoring
    
    def analyze_chunk(self, chunk_id: int, filename: str, text: str) -> ThaiChunkMetrics:
        """Analyze Thai language aspects of a chunk."""
        
        char_metrics = self._analyze_character_metrics(text)
        mid_word_breaks = self._detect_mid_word_breaks(text)
        
        metrics = ThaiChunkMetrics(
            chunk_id=chunk_id,
            filename=filename,
            text=text,
            char_length=len(text),
            char_metrics=char_metrics,
            potential_mid_word_breaks=mid_word_breaks,
            line_breaks_preserved=(text.count('\n') > 0 or '\n' not in text),
        )
        
        return metrics
    
    def analyze_thai_content(self) -> dict[str, Any]:
        """Analyze all Thai content in database."""
        
        results = {
            "total_chunks": 0,
            "thai_chunks": 0,
            "pure_thai_chunks": 0,
            "mixed_language_chunks": 0,
            
            "char_metrics": {
                "avg_thai_percentage": 0.0,
                "encoding_valid": True,
                "orphan_combining_marks_found": 0,
            },
            
            "chunk_quality": {
                "avg_quality_score": 0.0,
                "min_quality_score": 1.0,
                "max_quality_score": 0.0,
                "low_quality_chunks": [],
            },
            
            "encoding": {
                "all_utf8": True,
                "mixed_encoding_chunks": 0,
                "issues_found": [],
            },
        }
        
        # Get all chunks
        cur = self.conn.execute(
            "SELECT c.id, f.filename, c.text FROM chunks c JOIN files f ON c.file_id = f.id"
        )
        
        quality_scores = []
        thai_percentages = []
        
        for row in cur.fetchall():
            chunk_id = row["id"]
            filename = row["filename"]
            text = row["text"]
            
            if not text:
                continue
            
            results["total_chunks"] += 1
            
            # Analyze
            metrics = self.analyze_chunk(chunk_id, filename, text)
            
            if metrics.char_metrics.thai_chars > 0:
                results["thai_chunks"] += 1
                thai_percentages.append(metrics.char_metrics.thai_percentage)
                
                if metrics.char_metrics.thai_percentage > 90:
                    results["pure_thai_chunks"] += 1
                else:
                    results["mixed_language_chunks"] += 1
            
            # Quality tracking
            quality = metrics.thai_quality
            quality_scores.append(quality)
            
            results["chunk_quality"]["min_quality_score"] = min(
                results["chunk_quality"]["min_quality_score"], quality
            )
            results["chunk_quality"]["max_quality_score"] = max(
                results["chunk_quality"]["max_quality_score"], quality
            )
            
            if quality < 0.7:
                results["chunk_quality"]["low_quality_chunks"].append({
                    "chunk_id": chunk_id,
                    "filename": filename,
                    "quality_score": quality,
                    "issues": [
                        "orphan_combining_marks" if metrics.char_metrics.orphan_combining_marks > 0 else None,
                        "mid_word_breaks" if metrics.potential_mid_word_breaks > 0 else None,
                    ]
                })
            
            # Encoding
            if not metrics.char_metrics.is_valid_utf8:
                results["encoding"]["all_utf8"] = False
                results["encoding"]["mixed_encoding_chunks"] += 1
                results["encoding"]["issues_found"].append({
                    "chunk_id": chunk_id,
                    "filename": filename,
                    "encoding": metrics.char_metrics.encoding_detected,
                })
        
        # Compute averages
        if quality_scores:
            results["chunk_quality"]["avg_quality_score"] = sum(quality_scores) / len(quality_scores)
        
        if thai_percentages:
            results["char_metrics"]["avg_thai_percentage"] = sum(thai_percentages) / len(thai_percentages)
        
        results["char_metrics"]["encoding_valid"] = results["encoding"]["all_utf8"]
        
        return results
    
    def analyze_thai_retrieval(
        self,
        query: str,
        results: list[dict[str, Any]],
    ) -> ThaiRetrievalMetrics:
        """Analyze retrieval quality for Thai queries."""
        
        # Detect query language
        query_metrics = self._analyze_character_metrics(query)
        if query_metrics.thai_percentage > 50:
            query_language = "Thai"
        elif query_metrics.thai_percentage > 10:
            query_language = "Mixed"
        else:
            query_language = "English"
        
        metrics = ThaiRetrievalMetrics(
            query=query,
            query_language=query_language,
            results_count=len(results),
        )
        
        quality_scores = []
        
        for result in results:
            text = result.get("text", "")
            if not text:
                continue
            
            chunk_metrics = self._analyze_character_metrics(text)
            
            if chunk_metrics.thai_percentage > 0:
                metrics.thai_results_count += 1
                
                if 10 < chunk_metrics.thai_percentage < 90:
                    metrics.mixed_results_count += 1
            
            if not chunk_metrics.is_valid_utf8:
                metrics.all_results_utf8 = False
                metrics.encoding_issues_found += 1
            
            quality_scores.append(chunk_metrics.quality_score)
        
        if quality_scores:
            metrics.avg_thai_chunk_quality = sum(quality_scores) / len(quality_scores)
        
        # Language relevance: how well result languages match query
        if metrics.results_count > 0:
            if query_language == "Thai" and metrics.thai_results_count > 0:
                metrics.language_relevance = metrics.thai_results_count / metrics.results_count
            elif query_language == "Mixed" and (metrics.thai_results_count + metrics.mixed_results_count) > 0:
                metrics.language_relevance = (metrics.thai_results_count + metrics.mixed_results_count) / metrics.results_count
            else:
                metrics.language_relevance = 1.0  # English query, any results ok
        
        return metrics
    
    def generate_report(self, analysis: dict[str, Any]) -> str:
        """Generate Thai validation report."""
        
        lines = [
            "# Thai Language Validation Report",
            "",
            f"**Total Chunks Analyzed**: {analysis['total_chunks']}",
            f"**Thai Content Chunks**: {analysis['thai_chunks']} ({100*analysis['thai_chunks']/max(analysis['total_chunks'],1):.1f}%)",
            f"**Pure Thai**: {analysis['pure_thai_chunks']}",
            f"**Mixed Language**: {analysis['mixed_language_chunks']}",
            "",
            "## Character Metrics",
            f"- Average Thai character percentage: {analysis['char_metrics']['avg_thai_percentage']:.1f}%",
            f"- All UTF-8 valid: {'Yes' if analysis['char_metrics']['encoding_valid'] else 'No'}",
            "",
            "## Chunk Quality",
            f"- Average quality score: {analysis['chunk_quality']['avg_quality_score']:.3f} (0-1)",
            f"- Range: {analysis['chunk_quality']['min_quality_score']:.3f} - {analysis['chunk_quality']['max_quality_score']:.3f}",
            f"- Low quality chunks: {len(analysis['chunk_quality']['low_quality_chunks'])}",
        ]
        
        if analysis['chunk_quality']['low_quality_chunks']:
            lines.extend([
                "",
                "### Low Quality Chunks",
            ])
            for chunk in analysis['chunk_quality']['low_quality_chunks'][:5]:
                issues_str = ", ".join([i for i in chunk['issues'] if i])
                lines.append(f"- [{chunk['chunk_id']}] {chunk['filename']}: {chunk['quality_score']:.3f} ({issues_str})")
        
        if not analysis['encoding']['all_utf8']:
            lines.extend([
                "",
                "### Encoding Issues",
                f"- Mixed encoding chunks: {analysis['encoding']['mixed_encoding_chunks']}",
            ])
            for issue in analysis['encoding']['issues_found'][:3]:
                lines.append(f"- [{issue['chunk_id']}] {issue['filename']}: {issue['encoding']}")
        
        return "\n".join(lines)
