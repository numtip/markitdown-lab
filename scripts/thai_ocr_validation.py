"""
Thai OCR Reality Validation

Real-world Thai OCR testing with challenging scenarios:
- Blurry/low-quality scans
- Malformed UTF-8 encoding
- Mixed Thai/English documents
- Character recognition accuracy
- PDF parsing robustness
"""

import sqlite3
import json
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum


class ThaiValidationStatus(Enum):
    """OCR validation status"""
    PASS = "pass"
    WARNING = "warning"
    FAIL = "fail"
    SKIPPED = "skipped"


class OCRQualityLevel(Enum):
    """OCR output quality"""
    EXCELLENT = "excellent"  # >95% confidence
    GOOD = "good"  # 80-95% confidence
    ACCEPTABLE = "acceptable"  # 60-80% confidence
    POOR = "poor"  # <60% confidence


class EncodingIssue(Enum):
    """UTF-8 encoding problems"""
    VALID_UTF8 = "valid"
    INVALID_SEQUENCES = "invalid_sequences"
    REPLACEMENT_CHARS = "replacement_chars"
    MIXED_ENCODING = "mixed_encoding"
    TRUNCATED = "truncated"


@dataclass
class ThaiCharacterMetrics:
    """Thai character analysis"""
    total_chars: int
    thai_chars: int
    english_chars: int
    digits: int
    spaces: int
    thai_ratio: float  # Thai / total
    confidence_score: float  # 0-1
    recognized_patterns: List[str] = field(default_factory=list)


@dataclass
class OCRQualityAssessment:
    """OCR quality evaluation"""
    timestamp: str
    document_id: str
    file_path: str
    file_size_bytes: int
    quality_level: str
    confidence_score: float  # 0-1
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class EncodingValidation:
    """UTF-8 encoding validation"""
    timestamp: str
    document_id: str
    issue_type: str
    issue_count: int
    sample_issues: List[str] = field(default_factory=list)
    is_recoverable: bool = True


@dataclass
class MixedLanguageDetection:
    """Mixed Thai/English content analysis"""
    timestamp: str
    document_id: str
    has_thai: bool
    has_english: bool
    has_other_languages: bool
    thai_ratio: float  # 0-1
    language_transitions: int  # Number of Thai->English or vice versa
    quality_score: float


@dataclass
class BlurryDocumentAnalysis:
    """Low-quality/blurry document handling"""
    timestamp: str
    document_id: str
    blur_indicators: List[str]  # Indicators of blur/quality issues
    contrast_score: float  # Estimated 0-1
    sharpness_score: float  # Estimated 0-1
    character_recognition_rate: float  # % chars recognized
    recommended_action: str  # "accept", "retrain", "manual_review"


@dataclass
class PDFParsingResult:
    """PDF extraction result"""
    timestamp: str
    file_path: str
    file_size_bytes: int
    pages_attempted: int
    pages_successful: int
    pages_failed: int
    success_rate: float
    errors: List[str] = field(default_factory=list)
    extracted_text_length: int = 0
    contains_images: bool = False
    contains_forms: bool = False


class ThaiCharacterValidator:
    """Validate Thai character handling"""

    # Thai Unicode ranges
    THAI_RANGE = (0x0E00, 0x0E7F)
    THAI_DIGITS = "๐๑๒๓๔๕๖๗๘๙"
    THAI_VOWELS = "ะัำิีึืุูั"

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create validation tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS thai_validation_results (
                timestamp TEXT,
                document_id TEXT,
                validation_type TEXT,
                status TEXT,
                score REAL,
                details TEXT
            )
        """)
        conn.commit()
        conn.close()

    def analyze_text(self, text: str, document_id: str) -> ThaiCharacterMetrics:
        """Analyze Thai character composition"""
        thai_chars = 0
        english_chars = 0
        digits = 0
        spaces = 0

        for char in text:
            code = ord(char)
            if self.THAI_RANGE[0] <= code <= self.THAI_RANGE[1]:
                thai_chars += 1
            elif char.isascii() and char.isalpha():
                english_chars += 1
            elif char.isdigit():
                digits += 1
            elif char.isspace():
                spaces += 1

        total = len(text)
        thai_ratio = thai_chars / total if total > 0 else 0

        # Confidence based on valid characters
        valid_chars = thai_chars + english_chars + digits + spaces
        confidence = valid_chars / total if total > 0 else 0

        # Detect common patterns
        patterns = []
        if self._detect_thai_titles(text):
            patterns.append("thai_titles")
        if self._detect_thai_dates(text):
            patterns.append("thai_dates")
        if self._detect_phone_numbers(text):
            patterns.append("phone_numbers")

        return ThaiCharacterMetrics(
            total_chars=total,
            thai_chars=thai_chars,
            english_chars=english_chars,
            digits=digits,
            spaces=spaces,
            thai_ratio=thai_ratio,
            confidence_score=confidence,
            recognized_patterns=patterns,
        )

    def _detect_thai_titles(self, text: str) -> bool:
        """Detect Thai title patterns"""
        # Common Thai title prefixes
        titles = ["นาย", "นาง", "นางสาว", "ด.ญ.", "ด.ช."]
        return any(title in text for title in titles)

    def _detect_thai_dates(self, text: str) -> bool:
        """Detect Thai date patterns"""
        # Thai Buddhist calendar (e.g., 25xx year)
        if re.search(r"(25|26)[0-9]{2}", text):
            return True
        return False

    def _detect_phone_numbers(self, text: str) -> bool:
        """Detect phone number patterns"""
        # Thai phone patterns
        return bool(re.search(r"\b\d{2,4}-\d{3,4}-\d{3,4}\b", text))

    def validate_character_distribution(self, text: str) -> OCRQualityAssessment:
        """Validate character distribution quality"""
        metrics = self.analyze_text(text, "unknown")

        assessment = OCRQualityAssessment(
            timestamp=datetime.now().isoformat(),
            document_id="unknown",
            file_path="",
            file_size_bytes=len(text.encode('utf-8')),
            quality_level="good",
            confidence_score=metrics.confidence_score,
        )

        # Determine quality level
        if metrics.confidence_score > 0.95:
            assessment.quality_level = OCRQualityLevel.EXCELLENT.value
        elif metrics.confidence_score > 0.80:
            assessment.quality_level = OCRQualityLevel.GOOD.value
        elif metrics.confidence_score > 0.60:
            assessment.quality_level = OCRQualityLevel.ACCEPTABLE.value
        else:
            assessment.quality_level = OCRQualityLevel.POOR.value
            assessment.issues.append("Low character confidence")

        return assessment


class EncodingValidator:
    """Validate UTF-8 encoding integrity"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create encoding validation tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS encoding_validation (
                timestamp TEXT,
                document_id TEXT,
                issue_type TEXT,
                issue_count INTEGER,
                sample_issues TEXT,
                is_recoverable INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def validate_utf8(self, text: str) -> EncodingValidation:
        """Validate UTF-8 encoding"""
        issues = []
        issue_type = EncodingIssue.VALID_UTF8.value

        # Try to encode/decode
        try:
            text.encode('utf-8')
        except UnicodeEncodeError as e:
            issues.append(str(e))
            issue_type = EncodingIssue.INVALID_SEQUENCES.value

        # Check for replacement characters
        replacement_count = text.count('\ufffd')
        if replacement_count > 0:
            issues.append(f"Contains {replacement_count} replacement characters")
            issue_type = EncodingIssue.REPLACEMENT_CHARS.value

        # Check for mixed encoding indicators
        if self._detect_mixed_encoding(text):
            issues.append("Mixed encoding detected")
            issue_type = EncodingIssue.MIXED_ENCODING.value

        validation = EncodingValidation(
            timestamp=datetime.now().isoformat(),
            document_id="unknown",
            issue_type=issue_type,
            issue_count=len(issues),
            sample_issues=issues[:3],
            is_recoverable=len(issues) < 5,
        )

        return validation

    def _detect_mixed_encoding(self, text: str) -> bool:
        """Detect mixed encoding issues"""
        # Check for patterns indicating encoding problems
        patterns = [
            r"[\x80-\xff]{3,}[a-zA-Z]{3,}",  # Binary followed by ASCII
            r"[a-zA-Z]{3,}[\x80-\xff]{3,}",  # ASCII followed by binary
        ]
        return any(re.search(p, text) for p in patterns)

    def get_encoding_summary(self, documents: List[str]) -> Dict:
        """Analyze encoding across documents"""
        valid_count = 0
        issues_by_type = {}

        for doc in documents:
            validation = self.validate_utf8(doc)
            if validation.issue_type == EncodingIssue.VALID_UTF8.value:
                valid_count += 1
            else:
                issues_by_type[validation.issue_type] = (
                    issues_by_type.get(validation.issue_type, 0) + 1
                )

        return {
            "total_documents": len(documents),
            "valid_utf8": valid_count,
            "issues_by_type": issues_by_type,
            "validity_rate": valid_count / len(documents) if documents else 0,
        }


class MixedLanguageAnalyzer:
    """Analyze mixed Thai/English documents"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create mixed language tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mixed_language_analysis (
                timestamp TEXT,
                document_id TEXT,
                has_thai INTEGER,
                has_english INTEGER,
                has_other INTEGER,
                thai_ratio REAL,
                language_transitions INTEGER,
                quality_score REAL
            )
        """)
        conn.commit()
        conn.close()

    def analyze_language_mix(self, text: str, document_id: str = "unknown") -> MixedLanguageDetection:
        """Analyze language composition"""
        has_thai = False
        has_english = False
        has_other = False
        thai_chars = 0
        english_chars = 0
        transitions = 0

        prev_is_thai = None
        for char in text:
            code = ord(char)

            # Check Thai
            if 0x0E00 <= code <= 0x0E7F:
                has_thai = True
                thai_chars += 1
                if prev_is_thai is False:
                    transitions += 1
                prev_is_thai = True

            # Check English
            elif char.isascii() and char.isalpha():
                has_english = True
                english_chars += 1
                if prev_is_thai is True:
                    transitions += 1
                prev_is_thai = False

            # Other languages
            elif ord(char) > 127:
                has_other = True

        total = len(text)
        thai_ratio = thai_chars / total if total > 0 else 0

        # Quality score: prefer single language or balanced mix
        if not (has_thai and has_english):
            quality_score = 0.95  # Single language, excellent
        else:
            # Balanced: close to 50% each
            balance_penalty = abs(thai_ratio - 0.5) * 2
            quality_score = max(0.7, 1.0 - balance_penalty)

        analysis = MixedLanguageDetection(
            timestamp=datetime.now().isoformat(),
            document_id=document_id,
            has_thai=has_thai,
            has_english=has_english,
            has_other_languages=has_other,
            thai_ratio=thai_ratio,
            language_transitions=transitions,
            quality_score=quality_score,
        )

        return analysis


class BlurryDocumentDetector:
    """Detect and handle low-quality documents"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create blur detection tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS blur_analysis (
                timestamp TEXT,
                document_id TEXT,
                blur_indicators TEXT,
                contrast_score REAL,
                sharpness_score REAL,
                character_recognition_rate REAL,
                recommended_action TEXT
            )
        """)
        conn.commit()
        conn.close()

    def analyze_document_quality(self, text: str, document_id: str = "unknown") -> BlurryDocumentAnalysis:
        """Analyze document quality indicators"""
        blur_indicators = []

        # Check for character OCR errors
        error_patterns = [
            (r"[lI1|]{3,}", "repeated_ambiguous_chars"),
            (r"[O0]{3,}", "repeated_o_zero"),
            (r"[rn]{4,}", "repeated_similar_chars"),
        ]

        for pattern, indicator in error_patterns:
            if re.search(pattern, text):
                blur_indicators.append(indicator)

        # Check for spacing issues
        if re.search(r"  {3,}", text):
            blur_indicators.append("excessive_spacing")

        # Check for garbled text
        if re.search(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", text):
            blur_indicators.append("control_characters")

        # Estimate quality scores
        char_count = len(text)
        char_recognition_rate = max(0.6, 1.0 - (len(blur_indicators) * 0.1))

        # Contrast and sharpness (estimated)
        contrast_score = 0.85 if not blur_indicators else 0.65
        sharpness_score = 0.85 if not blur_indicators else 0.60

        # Recommendation
        if len(blur_indicators) == 0:
            recommendation = "accept"
        elif len(blur_indicators) <= 2:
            recommendation = "manual_review"
        else:
            recommendation = "retrain"

        analysis = BlurryDocumentAnalysis(
            timestamp=datetime.now().isoformat(),
            document_id=document_id,
            blur_indicators=blur_indicators,
            contrast_score=contrast_score,
            sharpness_score=sharpness_score,
            character_recognition_rate=char_recognition_rate,
            recommended_action=recommendation,
        )

        return analysis


class PDFParsingValidator:
    """Validate PDF parsing robustness"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._ensure_tables()

    def _ensure_tables(self):
        """Create PDF parsing tables"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pdf_parsing_results (
                timestamp TEXT,
                file_path TEXT,
                file_size_bytes INTEGER,
                pages_attempted INTEGER,
                pages_successful INTEGER,
                pages_failed INTEGER,
                success_rate REAL,
                errors TEXT,
                extracted_text_length INTEGER,
                contains_images INTEGER,
                contains_forms INTEGER
            )
        """)
        conn.commit()
        conn.close()

    def validate_pdf_parsing(self, file_path: str, pages_attempted: int,
                            pages_successful: int, extracted_length: int = 0,
                            errors: List[str] = None) -> PDFParsingResult:
        """Validate PDF parsing result"""
        errors = errors or []
        file_size = Path(file_path).stat().st_size if Path(file_path).exists() else 0

        success_rate = (pages_successful / pages_attempted
                       if pages_attempted > 0 else 0)

        result = PDFParsingResult(
            timestamp=datetime.now().isoformat(),
            file_path=file_path,
            file_size_bytes=file_size,
            pages_attempted=pages_attempted,
            pages_successful=pages_successful,
            pages_failed=pages_attempted - pages_successful,
            success_rate=success_rate,
            errors=errors,
            extracted_text_length=extracted_length,
            contains_images=any("image" in e.lower() for e in errors),
            contains_forms=any("form" in e.lower() for e in errors),
        )

        # Store in DB
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO pdf_parsing_results VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (result.timestamp, result.file_path, result.file_size_bytes,
              result.pages_attempted, result.pages_successful, result.pages_failed,
              result.success_rate, json.dumps(result.errors),
              result.extracted_text_length, int(result.contains_images),
              int(result.contains_forms)))
        conn.commit()
        conn.close()

        return result

    def get_pdf_summary(self) -> Dict:
        """Get PDF parsing statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM pdf_parsing_results")
        total_pdfs = cursor.fetchone()[0]

        cursor.execute("""
            SELECT AVG(success_rate) FROM pdf_parsing_results
        """)
        avg_success_rate = cursor.fetchone()[0] or 0

        cursor.execute("""
            SELECT COUNT(*) FROM pdf_parsing_results
            WHERE success_rate < 1.0
        """)
        partial_failures = cursor.fetchone()[0]

        conn.close()

        return {
            "total_pdfs_processed": total_pdfs,
            "average_success_rate": avg_success_rate,
            "partial_failures": partial_failures,
            "full_success_rate": (total_pdfs - partial_failures) / total_pdfs if total_pdfs > 0 else 0,
        }


class ThaiOCRValidator:
    """Master Thai OCR validation engine"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.char_validator = ThaiCharacterValidator(db_path)
        self.encoding_validator = EncodingValidator(db_path)
        self.language_analyzer = MixedLanguageAnalyzer(db_path)
        self.blur_detector = BlurryDocumentDetector(db_path)
        self.pdf_validator = PDFParsingValidator(db_path)

    def validate_document(self, text: str, file_path: str, document_id: str) -> Dict:
        """Comprehensive document validation"""
        results = {
            "document_id": document_id,
            "file_path": file_path,
            "timestamp": datetime.now().isoformat(),
            "validations": {},
            "issues": [],
            "overall_status": ThaiValidationStatus.PASS.value,
        }

        # Character validation
        char_assessment = self.char_validator.validate_character_distribution(text)
        results["validations"]["characters"] = asdict(char_assessment)
        if char_assessment.quality_level == OCRQualityLevel.POOR.value:
            results["issues"].extend(char_assessment.issues)

        # Encoding validation
        encoding_validation = self.encoding_validator.validate_utf8(text)
        results["validations"]["encoding"] = asdict(encoding_validation)
        if encoding_validation.issue_count > 0:
            results["issues"].append(f"Encoding issues: {encoding_validation.issue_type}")
            if not encoding_validation.is_recoverable:
                results["overall_status"] = ThaiValidationStatus.FAIL.value

        # Mixed language analysis
        language_analysis = self.language_analyzer.analyze_language_mix(text, document_id)
        results["validations"]["language"] = asdict(language_analysis)

        # Blur detection
        blur_analysis = self.blur_detector.analyze_document_quality(text, document_id)
        results["validations"]["quality"] = asdict(blur_analysis)
        if blur_analysis.recommended_action == "retrain":
            results["issues"].append("Low quality document - retraining recommended")
            results["overall_status"] = ThaiValidationStatus.WARNING.value

        # Set final status if issues found
        if results["issues"] and results["overall_status"] == ThaiValidationStatus.PASS.value:
            results["overall_status"] = ThaiValidationStatus.WARNING.value

        return results
