# RAE HTML Connector Plan

## Goal

Prepare HTML ingestion for RAE-style connector workflows while keeping the current implementation local and lightweight.

## Current Behavior

HTML and HTM files are cleaned locally with BeautifulSoup, scripts and layout noise are removed, and readable content is extracted for Markdown output.

Metadata such as the HTML title and description are preserved in YAML frontmatter when frontmatter is enabled.

## Future Direction

1. Add source-specific cleanup rules for article pages, dashboard pages, and archived docs.
2. Add optional readability heuristics for boilerplate-heavy pages.
3. Add structured metadata capture for canonical URL, author, and published time when present.
4. Add source tagging so RAE workflows can distinguish connector output from generic document ingestion.
5. Add an optional remote connector adapter only after the local HTML path is stable.

## Stability Rule

Prefer deterministic local cleanup over network fetches or heavier browser automation unless a future connector explicitly needs them.