#!/usr/bin/env python3
"""
RAE Legacy HTML Connector Prototype

Handles:
- RAE-formatted HTML exports
- Recovery and Evacuation file structure
- Legacy metadata extraction
- Batch HTML processing
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RAEMetadata:
    """Extracted metadata from RAE HTML."""
    source_server: str = ""
    source_ip: str = ""
    export_date: str = ""
    export_reason: str = ""
    file_structure_type: str = ""
    total_items: int = 0
    archive_format: str = ""


@dataclass
class RAEHTMLDocument:
    """Parsed RAE HTML document."""
    filename: str
    title: str = ""
    metadata: RAEMetadata = None
    content_sections: list[dict[str, Any]] = None
    is_valid_rae_format: bool = True
    parsing_issues: list[str] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = RAEMetadata()
        if self.content_sections is None:
            self.content_sections = []
        if self.parsing_issues is None:
            self.parsing_issues = []


class RAEHTMLConnector:
    """Connector for RAE legacy HTML archives."""
    
    # Patterns for RAE HTML detection
    RAE_PATTERNS = {
        "export_header": re.compile(
            r"<!--\s*RAE\s+Export|RAE\s+Archive|Recovery\s+and\s+Evacuation",
            re.IGNORECASE
        ),
        "server_info": re.compile(
            r"Server:\s*([^\n<]+)|IP:\s*(\d+\.\d+\.\d+\.\d+)",
            re.IGNORECASE
        ),
        "export_date": re.compile(
            r"Export[ed]?\s+(?:on\s+)?(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})",
            re.IGNORECASE
        ),
        "content_section": re.compile(
            r"<(?:article|section|div)\s+(?:class|id)=['\"]?([^'\">\s]+)['\"]?[^>]*>(.+?)</(?:article|section|div)>",
            re.IGNORECASE | re.DOTALL
        ),
    }
    
    def __init__(self) -> None:
        pass
    
    def detect_rae_format(self, html_content: str) -> bool:
        """Detect if HTML is RAE format."""
        return bool(self.RAE_PATTERNS["export_header"].search(html_content))
    
    def extract_metadata(self, html_content: str) -> RAEMetadata:
        """Extract metadata from RAE HTML."""
        
        metadata = RAEMetadata()
        
        # Extract server info
        match = self.RAE_PATTERNS["server_info"].search(html_content)
        if match:
            if match.group(1):
                metadata.source_server = match.group(1).strip()
            if match.group(2):
                metadata.source_ip = match.group(2)
        
        # Extract export date
        match = self.RAE_PATTERNS["export_date"].search(html_content)
        if match:
            metadata.export_date = match.group(1)
        
        # Detect export reason
        if "backup" in html_content.lower():
            metadata.export_reason = "Backup"
        elif "recovery" in html_content.lower():
            metadata.export_reason = "Recovery"
        elif "evacuation" in html_content.lower():
            metadata.export_reason = "Evacuation"
        elif "migration" in html_content.lower():
            metadata.export_reason = "Migration"
        
        # Detect archive format
        if ".tar" in html_content.lower() or "tar.gz" in html_content.lower():
            metadata.archive_format = "tar.gz"
        elif ".zip" in html_content.lower():
            metadata.archive_format = "zip"
        elif ".7z" in html_content.lower():
            metadata.archive_format = "7z"
        
        return metadata
    
    def parse_rae_html(self, filename: str, html_content: str) -> RAEHTMLDocument:
        """Parse RAE HTML document."""
        
        doc = RAEHTMLDocument(filename=filename)
        
        # Check if valid RAE format
        doc.is_valid_rae_format = self.detect_rae_format(html_content)
        
        # Extract title
        title_match = re.search(r"<title>([^<]+)</title>", html_content, re.IGNORECASE)
        if title_match:
            doc.title = title_match.group(1).strip()
        
        # Extract metadata
        doc.metadata = self.extract_metadata(html_content)
        
        # Parse content sections
        sections = self.RAE_PATTERNS["content_section"].findall(html_content)
        for section_name, section_content in sections:
            # Clean HTML tags from content
            clean_content = re.sub(r"<[^>]+>", "", section_content)
            clean_content = re.sub(r"\s+", " ", clean_content).strip()
            
            doc.content_sections.append({
                "section_name": section_name,
                "content_length": len(clean_content),
                "text": clean_content[:1000],  # First 1000 chars
            })
        
        # Validate parsing
        if doc.is_valid_rae_format and len(doc.content_sections) == 0:
            doc.parsing_issues.append("No content sections found in RAE HTML")
        
        if not doc.title:
            doc.parsing_issues.append("No title found")
        
        if len(html_content) > 50 * 1_000_000:
            doc.parsing_issues.append("HTML document exceeds 50 MB")
        
        return doc
    
    def extract_text_from_rae(self, html_content: str) -> str:
        """Extract clean text from RAE HTML."""
        
        # Remove script and style tags
        text = re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)
        
        # Decode HTML entities
        text = text.replace("&nbsp;", " ")
        text = text.replace("&lt;", "<")
        text = text.replace("&gt;", ">")
        text = text.replace("&amp;", "&")
        
        # Clean whitespace
        text = re.sub(r"\s+", " ", text).strip()
        
        return text
    
    def batch_process_rae_html(
        self,
        input_dir: Path,
    ) -> list[RAEHTMLDocument]:
        """Process all RAE HTML files in directory."""
        
        documents = []
        
        for html_file in input_dir.glob("*.html"):
            try:
                with open(html_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                
                doc = self.parse_rae_html(html_file.name, content)
                documents.append(doc)
                
            except Exception as e:
                doc = RAEHTMLDocument(filename=html_file.name)
                doc.parsing_issues.append(f"Error reading file: {str(e)}")
                documents.append(doc)
        
        return documents
    
    def generate_rae_report(self, documents: list[RAEHTMLDocument]) -> str:
        """Generate report on RAE HTML processing."""
        
        lines = [
            "# RAE Legacy HTML Processing Report",
            f"\n**Total Files**: {len(documents)}",
        ]
        
        valid_count = sum(1 for d in documents if d.is_valid_rae_format)
        lines.append(f"**Valid RAE Format**: {valid_count}/{len(documents)}")
        
        total_sections = sum(len(d.content_sections) for d in documents)
        lines.append(f"**Total Sections**: {total_sections}")
        
        lines.append("\n## Details\n")
        
        for doc in documents[:10]:  # Show first 10
            lines.append(f"### {doc.filename}")
            lines.append(f"- Valid RAE: {'Yes' if doc.is_valid_rae_format else 'No'}")
            if doc.title:
                lines.append(f"- Title: {doc.title}")
            if doc.metadata.source_server:
                lines.append(f"- Source: {doc.metadata.source_server}")
            if doc.metadata.export_reason:
                lines.append(f"- Reason: {doc.metadata.export_reason}")
            lines.append(f"- Sections: {len(doc.content_sections)}")
            
            if doc.parsing_issues:
                lines.append("- Issues:")
                for issue in doc.parsing_issues:
                    lines.append(f"  - {issue}")
            
            lines.append("")
        
        return "\n".join(lines)


class RAEBatchProcessor:
    """Batch processor for RAE HTML archives."""
    
    def __init__(self, input_dir: Path, output_dir: Path) -> None:
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.connector = RAEHTMLConnector()
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def process_archive(self) -> dict[str, Any]:
        """Process entire RAE archive."""
        
        results = {
            "input_files": 0,
            "processed_files": 0,
            "valid_rae_files": 0,
            "failed_files": 0,
            "total_sections_extracted": 0,
            "output_files": [],
        }
        
        # Find all HTML files
        html_files = list(self.input_dir.glob("**/*.html"))
        results["input_files"] = len(html_files)
        
        for html_file in html_files:
            try:
                with open(html_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                
                doc = self.connector.parse_rae_html(html_file.name, content)
                
                if doc.is_valid_rae_format:
                    results["valid_rae_files"] += 1
                
                results["total_sections_extracted"] += len(doc.content_sections)
                results["processed_files"] += 1
                
                # Export as markdown
                md_path = self.output_dir / f"{html_file.stem}.md"
                self._export_as_markdown(doc, md_path)
                results["output_files"].append(str(md_path))
                
            except Exception as e:
                results["failed_files"] += 1
        
        return results
    
    def _export_as_markdown(self, doc: RAEHTMLDocument, output_path: Path) -> None:
        """Export RAE document as Markdown."""
        
        lines = []
        
        if doc.title:
            lines.append(f"# {doc.title}")
        
        # Metadata section
        if doc.metadata.source_server or doc.metadata.export_date:
            lines.append("\n## Metadata")
            if doc.metadata.source_server:
                lines.append(f"- Server: {doc.metadata.source_server}")
            if doc.metadata.source_ip:
                lines.append(f"- IP: {doc.metadata.source_ip}")
            if doc.metadata.export_date:
                lines.append(f"- Export Date: {doc.metadata.export_date}")
            if doc.metadata.export_reason:
                lines.append(f"- Reason: {doc.metadata.export_reason}")
        
        # Content sections
        if doc.content_sections:
            lines.append("\n## Content")
            for section in doc.content_sections:
                lines.append(f"\n### {section['section_name']}")
                lines.append(section["text"])
        
        output_path.write_text("\n".join(lines))
