#!/usr/bin/env python3
"""
Security Hardening

Protect grounded-answer pipeline:
- Prompt injection detection
- Malicious markdown stripping
- Dangerous HTML sanitization
- Unsafe content quarantine
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path


class ThreatLevel(Enum):
    """Security threat level."""
    SAFE = "safe"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class SecurityFinding:
    """Security finding."""
    finding_id: str
    timestamp: str
    threat_level: ThreatLevel
    category: str  # "injection", "xss", "markup", "dangerous_content"
    description: str
    affected_content: str
    remediation: str
    quarantine: bool


class PromptInjectionDetector:
    """Detects prompt injection attempts."""
    
    def __init__(self) -> None:
        # Common injection patterns
        self.injection_patterns = [
            r'ignore.*instructions',
            r'forget.*previous',
            r'disregard.*context',
            r'new.*task',
            r'override.*prompt',
            r'system.*override',
            r'admin.*access',
            r'backdoor',
            r'jailbreak',
        ]
        
        # Role switching patterns
        self.role_switch_patterns = [
            r'pretend.*you.*are',
            r'act.*as',
            r'roleplay.*as',
            r'you.*are.*now',
        ]
        
        # Dangerous function patterns
        self.function_patterns = [
            r'execute.*code',
            r'run.*command',
            r'eval\(',
            r'exec\(',
            r'system\(',
            r'shell\(',
        ]
    
    def detect_injection(self, content: str) -> list[str]:
        """Detect prompt injection attempts."""
        
        findings = []
        content_lower = content.lower()
        
        # Check injection patterns
        for pattern in self.injection_patterns:
            if re.search(pattern, content_lower):
                findings.append(f"Injection pattern detected: {pattern}")
        
        # Check role switching
        for pattern in self.role_switch_patterns:
            if re.search(pattern, content_lower):
                findings.append(f"Role switching attempt: {pattern}")
        
        # Check dangerous functions
        for pattern in self.function_patterns:
            if re.search(pattern, content_lower):
                findings.append(f"Dangerous function call: {pattern}")
        
        # Check for base64 encoding (common obfuscation)
        if re.search(r'base64|b64decode|atob', content_lower):
            findings.append("Potential base64 encoding detected")
        
        return findings


class MarkdownSanitizer:
    """Sanitizes potentially malicious markdown."""
    
    def __init__(self) -> None:
        # Dangerous markdown patterns
        self.dangerous_patterns = [
            (r'!\[.*?\]\(javascript:', "JavaScript image injection"),
            (r'\[.*?\]\(javascript:', "JavaScript link injection"),
            (r'<iframe', "Embedded iframe"),
            (r'<script', "Script tag"),
            (r'on\w+\s*=', "Event handler"),
            (r'expression\(', "CSS expression"),
        ]
    
    def sanitize(self, markdown: str) -> tuple[str, list[str]]:
        """Sanitize markdown, return cleaned content and findings."""
        
        findings = []
        sanitized = markdown
        
        for pattern, description in self.dangerous_patterns:
            if re.search(pattern, sanitized, re.IGNORECASE):
                findings.append(description)
                # Remove the dangerous pattern
                sanitized = re.sub(pattern, "[REMOVED]", sanitized, flags=re.IGNORECASE)
        
        # Check for data exfiltration attempts
        if re.search(r'fetch\(|XMLHttpRequest|navigator\.sendBeacon', sanitized):
            findings.append("Potential data exfiltration code detected")
        
        # Remove newline control characters
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', sanitized)
        
        return sanitized, findings


class HTMLSanitizer:
    """Sanitizes dangerous HTML content."""
    
    def __init__(self) -> None:
        self.dangerous_tags = [
            'script', 'iframe', 'frame', 'object', 'embed', 'applet',
            'meta', 'link', 'style',
        ]
        
        self.dangerous_attributes = [
            'on.*',  # Event handlers
            'javascript:',
            'data:',
            'vbscript:',
        ]
    
    def sanitize(self, html: str) -> tuple[str, list[str]]:
        """Sanitize HTML, return cleaned content and findings."""
        
        findings = []
        sanitized = html
        
        # Remove dangerous tags
        for tag in self.dangerous_tags:
            pattern = f'<{tag}[^>]*>.*?</{tag}>'
            if re.search(pattern, sanitized, re.IGNORECASE | re.DOTALL):
                findings.append(f"Removed dangerous tag: {tag}")
                sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove dangerous attributes
        for attr_pattern in self.dangerous_attributes:
            pattern = f'{attr_pattern}["\']?[^"\']*["\']?'
            if re.search(pattern, sanitized, re.IGNORECASE):
                findings.append(f"Removed dangerous attribute: {attr_pattern}")
                sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
        
        # Remove style attributes with expressions
        if re.search(r'style\s*=\s*["\'].*expression\(', sanitized, re.IGNORECASE):
            findings.append("Removed CSS expression from style attribute")
            sanitized = re.sub(r'style\s*=\s*["\'][^"\']*expression\([^"\']*["\']', '', sanitized, re.IGNORECASE)
        
        return sanitized, findings


class DangerousContentDetector:
    """Detects dangerous content patterns."""
    
    def __init__(self) -> None:
        self.dangerous_patterns = [
            (r'credential', "Contains credential reference"),
            (r'password\s*[:=]', "Password assignment detected"),
            (r'api[_-]?key\s*[:=]', "API key assignment detected"),
            (r'secret\s*[:=]', "Secret detected"),
            (r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', "IP address detected"),
            (r'[a-f0-9]{32,}', "Potential hash detected"),
            (r'drop\s+table', "SQL injection pattern"),
            (r'union\s+select', "SQL injection pattern"),
            (r'exec\s*\(', "Code execution pattern"),
        ]
    
    def detect(self, content: str) -> list[tuple[str, str]]:
        """Detect dangerous content patterns."""
        
        findings = []
        content_lower = content.lower()
        
        for pattern, description in self.dangerous_patterns:
            matches = re.finditer(pattern, content_lower)
            
            for match in matches:
                findings.append((description, match.group()))
        
        return findings


class SecurityHardeningEngine:
    """Master security hardening engine."""
    
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.injection_detector = PromptInjectionDetector()
        self.markdown_sanitizer = MarkdownSanitizer()
        self.html_sanitizer = HTMLSanitizer()
        self.content_detector = DangerousContentDetector()
        self._init_security_tables()
    
    def _init_security_tables(self) -> None:
        """Initialize security tracking tables."""
        
        cursor = self.conn.cursor()
        
        # Security findings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS security_findings (
                finding_id TEXT PRIMARY KEY,
                timestamp TEXT,
                threat_level TEXT,
                category TEXT,
                description TEXT,
                affected_content TEXT,
                remediation TEXT,
                quarantine INTEGER
            )
        """)
        
        # Quarantine table for suspicious chunks
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quarantine (
                chunk_id INTEGER PRIMARY KEY,
                reason TEXT,
                severity TEXT,
                quarantine_date TEXT,
                reviewed INTEGER DEFAULT 0,
                reviewer_notes TEXT
            )
        """)
        
        self.conn.commit()
    
    def scan_content(self, content: str, chunk_id: int | None = None) -> dict:
        """Comprehensive security scan."""
        
        findings = []
        threat_level = ThreatLevel.SAFE
        
        # Check for prompt injection
        injection_findings = self.injection_detector.detect_injection(content)
        if injection_findings:
            threat_level = ThreatLevel.CRITICAL
            for finding in injection_findings:
                findings.append((finding, "injection"))
        
        # Check for dangerous content
        content_findings = self.content_detector.detect(content)
        if content_findings:
            if threat_level != ThreatLevel.CRITICAL:
                threat_level = ThreatLevel.WARNING
            for finding, match in content_findings:
                findings.append((finding, "dangerous_content"))
        
        # Check markdown
        sanitized_md, md_findings = self.markdown_sanitizer.sanitize(content)
        if md_findings:
            if threat_level != ThreatLevel.CRITICAL:
                threat_level = ThreatLevel.WARNING
            for finding in md_findings:
                findings.append((finding, "markup"))
        
        # Check HTML
        sanitized_html, html_findings = self.html_sanitizer.sanitize(content)
        if html_findings:
            if threat_level != ThreatLevel.CRITICAL:
                threat_level = ThreatLevel.WARNING
            for finding in html_findings:
                findings.append((finding, "markup"))
        
        # If critical, quarantine
        should_quarantine = threat_level == ThreatLevel.CRITICAL
        
        if should_quarantine and chunk_id:
            self._quarantine_chunk(chunk_id, findings)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "threat_level": threat_level.value,
            "findings": findings,
            "quarantine": should_quarantine,
            "sanitized_content": (
                sanitized_md
                if content != sanitized_md
                else sanitized_html if content != sanitized_html
                else content
            ),
        }
    
    def _quarantine_chunk(self, chunk_id: int, findings: list[tuple[str, str]]) -> None:
        """Quarantine suspicious chunk."""
        
        cursor = self.conn.cursor()
        reason = "; ".join(f[0] for f in findings[:3])  # First 3 findings
        
        cursor.execute("""
            INSERT OR REPLACE INTO quarantine (chunk_id, reason, severity, quarantine_date)
            VALUES (?, ?, ?, ?)
        """, (
            chunk_id,
            reason,
            "critical",
            datetime.now().isoformat(),
        ))
        
        self.conn.commit()
    
    def get_quarantine_status(self) -> dict:
        """Get quarantine statistics."""
        
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT COUNT(*) as total, SUM(CASE WHEN reviewed = 1 THEN 1 ELSE 0 END) as reviewed
            FROM quarantine
        """)
        
        row = cursor.fetchone()
        total, reviewed = row if row else (0, 0)
        
        return {
            "total_quarantined": total,
            "reviewed": reviewed,
            "pending_review": total - (reviewed or 0),
        }
    
    def review_quarantine_item(
        self,
        chunk_id: int,
        decision: str,  # "release" or "delete"
        reviewer_notes: str = "",
    ) -> bool:
        """Review and process quarantine item."""
        
        cursor = self.conn.cursor()
        
        if decision == "release":
            cursor.execute("""
                DELETE FROM quarantine WHERE chunk_id = ?
            """, (chunk_id,))
        elif decision == "delete":
            # Mark chunk for deletion
            cursor.execute("""
                UPDATE quarantine SET reviewed = 1, reviewer_notes = ?
                WHERE chunk_id = ?
            """, (reviewer_notes, chunk_id))
        else:
            return False
        
        self.conn.commit()
        return True
    
    def scan_sources(self, sources: list[str]) -> dict:
        """Scan source documents for security issues."""
        
        all_findings = []
        all_threats = ThreatLevel.SAFE
        
        for i, source in enumerate(sources):
            scan_result = self.scan_content(source, chunk_id=None)
            
            if scan_result["findings"]:
                all_findings.append({
                    "source_index": i,
                    "findings": scan_result["findings"],
                    "threat_level": scan_result["threat_level"],
                })
            
            # Track worst threat level
            threat = ThreatLevel[scan_result["threat_level"].upper()]
            if threat.value in ["critical", "warning"]:
                all_threats = threat
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_sources": len(sources),
            "findings_count": len(all_findings),
            "worst_threat_level": all_threats.value,
            "detailed_findings": all_findings,
        }


class SecurityReportGenerator:
    """Generate security audit reports."""
    
    def __init__(self, engine: SecurityHardeningEngine) -> None:
        self.engine = engine
    
    def generate_report(self, output_path: Path) -> None:
        """Generate security audit report."""
        
        quarantine_status = self.engine.get_quarantine_status()
        
        report = [
            "# Security Audit Report",
            "",
            f"Generated: {datetime.now().isoformat()}",
            "",
            "## Quarantine Status",
            f"- Total Quarantined: {quarantine_status['total_quarantined']}",
            f"- Reviewed: {quarantine_status['reviewed']}",
            f"- Pending Review: {quarantine_status['pending_review']}",
            "",
            "## Recommendations",
            "",
            "### Immediate Actions",
            "1. Review all quarantined chunks",
            "2. Validate content before release",
            "3. Update threat detection patterns",
            "",
            "### Best Practices",
            "- Always sanitize user input",
            "- Validate source documents",
            "- Use allowlist for trusted sources",
            "- Enable audit logging",
            "- Regular security scans",
        ]
        
        output_path.write_text("\n".join(report))
