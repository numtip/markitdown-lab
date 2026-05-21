#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import asdict
from pathlib import Path

from query_layer import QueryService


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export local ingestion artifacts.")
    parser.add_argument("--db-path", default="output/index.db")
    parser.add_argument("--output-dir", default="exports")
    parser.add_argument("--format", choices=["jsonl", "markdown", "bundle"], default="bundle")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--include-duplicates", action="store_true")
    parser.add_argument("--query", default="")
    parser.add_argument("--embed-model", default=None)
    return parser.parse_args(argv)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False))
            handle.write("\n")


def export_jsonl(service: QueryService, output_dir: Path, limit: int, include_duplicates: bool, query: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    files_rows = [dict(row) for row in service.list_files(limit)]
    chunks_rows = [dict(row) for row in service.list_chunks(limit)]
    if query:
        search_rows = [asdict(hit) for hit in service.search(query, limit=limit, include_duplicates=include_duplicates)]
        write_jsonl(output_dir / "search.jsonl", search_rows)
    write_jsonl(output_dir / "files.jsonl", files_rows)
    write_jsonl(output_dir / "chunks.jsonl", chunks_rows)
    return output_dir


def export_markdown(service: QueryService, output_dir: Path, limit: int) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    package_path = output_dir / "package.md"
    lines = ["# Markdown Package", ""]
    for row in service.list_files(limit):
        markdown_path = Path(row["markdown_path"])
        if not markdown_path.exists():
            continue
        lines.append(f"## {row['relative_path']}")
        lines.append("")
        lines.append(markdown_path.read_text(encoding="utf-8", errors="ignore"))
        lines.append("")
    package_path.write_text("\n".join(lines), encoding="utf-8")
    return package_path


def export_bundle(service: QueryService, output_dir: Path, limit: int, include_duplicates: bool, query: str) -> Path:
    bundle_dir = output_dir / "bundle"
    markdown_dir = bundle_dir / "markdown"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    markdown_dir.mkdir(parents=True, exist_ok=True)
    summary = service.db_summary()
    manifest = []
    for row in service.list_files(limit):
        record = dict(row)
        manifest.append(record)
        markdown_path = Path(record["markdown_path"])
        if markdown_path.exists():
            target_path = markdown_dir / markdown_path.name
            shutil.copy2(markdown_path, target_path)
    (bundle_dir / "bundle.json").write_text(json.dumps({"summary": summary, "manifest": manifest}, indent=2), encoding="utf-8")
    write_jsonl(bundle_dir / "manifest.jsonl", manifest)
    write_jsonl(bundle_dir / "chunks.jsonl", [dict(row) for row in service.list_chunks(limit)])
    if query:
        write_jsonl(bundle_dir / "search.jsonl", [asdict(hit) for hit in service.search(query, limit=limit, include_duplicates=include_duplicates)])
    return bundle_dir


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    service = QueryService(Path(args.db_path), embed_model=args.embed_model)
    try:
        output_dir = Path(args.output_dir)
        if args.format == "jsonl":
            export_jsonl(service, output_dir, args.limit, args.include_duplicates, args.query)
        elif args.format == "markdown":
            export_markdown(service, output_dir, args.limit)
        else:
            export_bundle(service, output_dir, args.limit, args.include_duplicates, args.query)
        return 0
    finally:
        service.close()


if __name__ == "__main__":
    raise SystemExit(main())
