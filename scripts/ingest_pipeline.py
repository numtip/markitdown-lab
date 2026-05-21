#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
import sqlite3
import struct
import sys
import time
from array import array
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from bs4 import BeautifulSoup
from markitdown import MarkItDown


SAFE_PART_RE = re.compile(r"[^A-Za-z0-9._-]+")
TOKEN_RE = re.compile(r"[A-Za-z0-9]+")
OCR_READY_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif", ".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}
SUPPORTED_EXTENSIONS = OCR_READY_EXTENSIONS | {".txt", ".md", ".markdown", ".html", ".htm", ".csv", ".json", ".docx", ".pptx", ".xlsx", ".xls"}
PROFILE_PRESETS: dict[str, dict[str, Any]] = {
    "fast": {"frontmatter": False, "embed": False, "chunk_size": 1600},
    "archive": {"frontmatter": False, "embed": False, "chunk_size": 1200},
    "ai-ready": {"frontmatter": True, "embed": True, "chunk_size": 900},
}
DEFAULT_WATCH_INTERVAL = 2.0
DEFAULT_EMBED_DIMS = 64


@dataclass(frozen=True)
class SourceInfo:
    source_path: str
    relative_path: str
    filename: str
    extension: str
    size_bytes: int
    modified_time: str
    sha256: str
    supported: bool
    ocr_candidate: bool


@dataclass(frozen=True)
class IngestRecord:
    file_id: int = 0
    source_path: str = ""
    relative_path: str = ""
    filename: str = ""
    extension: str = ""
    size_bytes: int = 0
    modified_time: str = ""
    sha256: str = ""
    status: str = ""
    is_duplicate: bool = False
    duplicate_of_file_id: int | None = None
    duplicate_of_path: str = ""
    markdown_path: str = ""
    frontmatter_enabled: bool = False
    chunk_count: int = 0
    embedded_chunk_count: int = 0
    ocr_placeholder_path: str = ""
    text_length: int = 0
    notes: str = ""


@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: int
    file_id: int
    file_sha256: str
    source_path: str
    relative_path: str
    markdown_path: str
    chunk_index: int
    chunk_hash: str
    char_length: int
    text: str
    embedding_id: int | None
    embedding_model: str
    embedding_dims: int


@dataclass(frozen=True)
class Summary:
    scanned: int = 0
    converted: int = 0
    skipped: int = 0
    failed: int = 0
    duplicates: int = 0
    placeholders: int = 0
    chunks: int = 0
    embeddings: int = 0
    duration_seconds: float = 0.0
    source_bytes: int = 0
    output_bytes: int = 0
    db_bytes: int = 0
    embedding_bytes: int = 0


@dataclass(frozen=True)
class PipelineConfig:
    input_path: Path
    output_root: Path
    db_path: Path
    log_dir: Path
    profile: str
    frontmatter: bool
    embed: bool
    embed_model: str | None
    chunk_size: int
    watch: bool
    watch_interval: float


@dataclass(frozen=True)
class RunRecord:
    id: int = 0
    profile: str = ""
    input_path: str = ""
    watch: bool = False
    embed: bool = False
    embed_model: str = ""
    started_at: str = ""
    finished_at: str = ""
    duration_seconds: float = 0.0
    scanned: int = 0
    converted: int = 0
    skipped: int = 0
    failed: int = 0
    duplicates: int = 0
    placeholders: int = 0
    chunks: int = 0
    embeddings: int = 0
    source_bytes: int = 0
    output_bytes: int = 0
    db_bytes: int = 0
    embedding_bytes: int = 0
    files_per_second: float = 0.0
    mb_per_second: float = 0.0


class HashEmbeddingBackend:
    def __init__(self, dimensions: int = DEFAULT_EMBED_DIMS) -> None:
        self.name = "hash-embedding-v1"
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = TOKEN_RE.findall(text.lower())
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]


class SentenceTransformerBackend:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # type: ignore

        self.name = model_name
        self.model = SentenceTransformer(model_name, device="cpu")
        sample = self.model.encode(["probe"], convert_to_numpy=True)
        self.dimensions = int(sample.shape[1])

    def embed(self, text: str) -> list[float]:
        result = self.model.encode([text], convert_to_numpy=True, normalize_embeddings=True)
        return [float(value) for value in result[0].tolist()]


class EmbeddingFactory:
    @staticmethod
    def build(embed_enabled: bool, model_name: str | None, logger: logging.Logger) -> HashEmbeddingBackend | SentenceTransformerBackend | None:
        if not embed_enabled:
            return None
        if model_name:
            try:
                backend = SentenceTransformerBackend(model_name)
                logger.info("embedding backend: sentence-transformers (%s, dims=%d)", backend.name, backend.dimensions)
                return backend
            except Exception as exc:  # noqa: BLE001
                logger.warning("embedding model unavailable (%s); falling back to hash embeddings", exc)
        backend = HashEmbeddingBackend()
        logger.info("embedding backend: %s (dims=%d)", backend.name, backend.dimensions)
        return backend


class SQLiteIndex:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self._ensure_schema()

    def close(self) -> None:
        self.conn.close()

    def _ensure_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_path TEXT NOT NULL UNIQUE,
                relative_path TEXT NOT NULL,
                filename TEXT NOT NULL,
                extension TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                modified_time TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL,
                is_duplicate INTEGER NOT NULL DEFAULT 0,
                duplicate_of_file_id INTEGER,
                markdown_path TEXT NOT NULL,
                frontmatter_enabled INTEGER NOT NULL DEFAULT 0,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                embedded_chunk_count INTEGER NOT NULL DEFAULT 0,
                ocr_placeholder_path TEXT NOT NULL DEFAULT '',
                text_length INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                chunk_hash TEXT NOT NULL,
                char_length INTEGER NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE,
                UNIQUE(file_id, chunk_index)
            );

            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chunk_id INTEGER NOT NULL UNIQUE,
                model_name TEXT NOT NULL,
                dims INTEGER NOT NULL,
                vector_blob BLOB NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(chunk_id) REFERENCES chunks(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS duplicate_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                duplicate_of_file_id INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE,
                FOREIGN KEY(duplicate_of_file_id) REFERENCES files(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS failed_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER NOT NULL,
                stage TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(file_id) REFERENCES files(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile TEXT NOT NULL,
                input_path TEXT NOT NULL,
                watch INTEGER NOT NULL,
                embed INTEGER NOT NULL,
                embed_model TEXT NOT NULL DEFAULT '',
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL DEFAULT '',
                duration_seconds REAL NOT NULL DEFAULT 0,
                scanned INTEGER NOT NULL DEFAULT 0,
                converted INTEGER NOT NULL DEFAULT 0,
                skipped INTEGER NOT NULL DEFAULT 0,
                failed INTEGER NOT NULL DEFAULT 0,
                duplicates INTEGER NOT NULL DEFAULT 0,
                placeholders INTEGER NOT NULL DEFAULT 0,
                chunks INTEGER NOT NULL DEFAULT 0,
                embeddings INTEGER NOT NULL DEFAULT 0,
                source_bytes INTEGER NOT NULL DEFAULT 0,
                output_bytes INTEGER NOT NULL DEFAULT 0,
                db_bytes INTEGER NOT NULL DEFAULT 0,
                embedding_bytes INTEGER NOT NULL DEFAULT 0,
                files_per_second REAL NOT NULL DEFAULT 0,
                mb_per_second REAL NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_files_sha256 ON files(sha256);
            CREATE INDEX IF NOT EXISTS idx_files_status ON files(status);
            CREATE INDEX IF NOT EXISTS idx_chunks_file_id ON chunks(file_id);
            CREATE INDEX IF NOT EXISTS idx_embeddings_chunk_id ON embeddings(chunk_id);
            CREATE INDEX IF NOT EXISTS idx_duplicates_file_id ON duplicate_relationships(file_id);
            CREATE INDEX IF NOT EXISTS idx_failed_file_id ON failed_files(file_id);
            CREATE INDEX IF NOT EXISTS idx_runs_started_at ON runs(started_at);
            """
        )
        self.conn.commit()

    def clear_file_children(self, file_id: int) -> None:
        self.conn.execute("DELETE FROM embeddings WHERE chunk_id IN (SELECT id FROM chunks WHERE file_id = ?)", (file_id,))
        self.conn.execute("DELETE FROM chunks WHERE file_id = ?", (file_id,))
        self.conn.execute("DELETE FROM duplicate_relationships WHERE file_id = ?", (file_id,))
        self.conn.execute("DELETE FROM failed_files WHERE file_id = ?", (file_id,))

    def get_file_by_source(self, source_path: str) -> sqlite3.Row | None:
        cur = self.conn.execute("SELECT * FROM files WHERE source_path = ?", (source_path,))
        return cur.fetchone()

    def get_file_by_sha(self, sha256: str) -> sqlite3.Row | None:
        cur = self.conn.execute(
            "SELECT * FROM files WHERE sha256 = ? AND status IN ('converted', 'ocr-queued') ORDER BY id ASC LIMIT 1",
            (sha256,),
        )
        return cur.fetchone()

    def upsert_file(self, record: IngestRecord) -> int:
        existing = self.get_file_by_source(record.source_path)
        now = utc_now()
        values = (
            record.source_path,
            record.relative_path,
            record.filename,
            record.extension,
            record.size_bytes,
            record.modified_time,
            record.sha256,
            record.status,
            1 if record.is_duplicate else 0,
            record.duplicate_of_file_id,
            record.markdown_path,
            1 if record.frontmatter_enabled else 0,
            record.chunk_count,
            record.embedded_chunk_count,
            record.ocr_placeholder_path,
            record.text_length,
            record.notes,
            now,
            now,
        )
        if existing:
            file_id = int(existing["id"])
            self.clear_file_children(file_id)
            self.conn.execute(
                """
                UPDATE files
                   SET relative_path = ?, filename = ?, extension = ?, size_bytes = ?, modified_time = ?, sha256 = ?,
                       status = ?, is_duplicate = ?, duplicate_of_file_id = ?, markdown_path = ?, frontmatter_enabled = ?,
                       chunk_count = ?, embedded_chunk_count = ?, ocr_placeholder_path = ?, text_length = ?, notes = ?,
                       updated_at = ?
                 WHERE id = ?
                """,
                (
                    record.relative_path,
                    record.filename,
                    record.extension,
                    record.size_bytes,
                    record.modified_time,
                    record.sha256,
                    record.status,
                    1 if record.is_duplicate else 0,
                    record.duplicate_of_file_id,
                    record.markdown_path,
                    1 if record.frontmatter_enabled else 0,
                    record.chunk_count,
                    record.embedded_chunk_count,
                    record.ocr_placeholder_path,
                    record.text_length,
                    record.notes,
                    now,
                    file_id,
                ),
            )
        else:
            cur = self.conn.execute(
                """
                INSERT INTO files (
                    source_path, relative_path, filename, extension, size_bytes, modified_time, sha256, status,
                    is_duplicate, duplicate_of_file_id, markdown_path, frontmatter_enabled, chunk_count,
                    embedded_chunk_count, ocr_placeholder_path, text_length, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            file_id = int(cur.lastrowid)
        return file_id

    def insert_duplicate_relationship(self, file_id: int, duplicate_of_file_id: int, sha256: str) -> None:
        self.conn.execute(
            "INSERT INTO duplicate_relationships (file_id, duplicate_of_file_id, sha256, created_at) VALUES (?, ?, ?, ?)",
            (file_id, duplicate_of_file_id, sha256, utc_now()),
        )

    def insert_failed_file(self, file_id: int, stage: str, reason: str) -> None:
        self.conn.execute(
            "INSERT INTO failed_files (file_id, stage, reason, created_at) VALUES (?, ?, ?, ?)",
            (file_id, stage, reason, utc_now()),
        )

    def insert_chunk(self, file_id: int, chunk_index: int, chunk_hash: str, char_length: int, text: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO chunks (file_id, chunk_index, chunk_hash, char_length, text, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (file_id, chunk_index, chunk_hash, char_length, text, utc_now()),
        )
        return int(cur.lastrowid)

    def insert_embedding(self, chunk_id: int, model_name: str, dims: int, vector: list[float]) -> int:
        blob = array("f", vector).tobytes()
        cur = self.conn.execute(
            "INSERT INTO embeddings (chunk_id, model_name, dims, vector_blob, created_at) VALUES (?, ?, ?, ?, ?)",
            (chunk_id, model_name, dims, blob, utc_now()),
        )
        return int(cur.lastrowid)

    def start_run(self, profile: str, input_path: str, watch: bool, embed: bool, embed_model: str) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO runs (
                profile, input_path, watch, embed, embed_model, started_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (profile, input_path, 1 if watch else 0, 1 if embed else 0, embed_model, utc_now()),
        )
        return int(cur.lastrowid)

    def finish_run(self, run_id: int, summary: Summary) -> None:
        self.conn.execute(
            """
            UPDATE runs
               SET finished_at = ?, duration_seconds = ?, scanned = ?, converted = ?, skipped = ?, failed = ?,
                   duplicates = ?, placeholders = ?, chunks = ?, embeddings = ?, source_bytes = ?, output_bytes = ?,
                   db_bytes = ?, embedding_bytes = ?, files_per_second = ?, mb_per_second = ?
             WHERE id = ?
            """,
            (
                utc_now(),
                summary.duration_seconds,
                summary.scanned,
                summary.converted,
                summary.skipped,
                summary.failed,
                summary.duplicates,
                summary.placeholders,
                summary.chunks,
                summary.embeddings,
                summary.source_bytes,
                summary.output_bytes,
                summary.db_bytes,
                summary.embedding_bytes,
                (summary.scanned / summary.duration_seconds) if summary.duration_seconds > 0 else 0.0,
                ((summary.source_bytes / 1_000_000) / summary.duration_seconds) if summary.duration_seconds > 0 else 0.0,
                run_id,
            ),
        )

    def list_runs(self, limit: int = 50) -> list[sqlite3.Row]:
        cur = self.conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))
        return list(cur.fetchall())

    def list_files(self, limit: int = 500) -> list[sqlite3.Row]:
        cur = self.conn.execute("SELECT * FROM files ORDER BY id DESC LIMIT ?", (limit,))
        return list(cur.fetchall())

    def list_chunks(self, limit: int = 500) -> list[sqlite3.Row]:
        cur = self.conn.execute(
            """
            SELECT chunks.*, files.source_path, files.relative_path, files.status, files.is_duplicate
              FROM chunks
              JOIN files ON files.id = chunks.file_id
             ORDER BY chunks.id DESC
             LIMIT ?
            """,
            (limit,),
        )
        return list(cur.fetchall())

    def list_failures(self, limit: int = 200) -> list[sqlite3.Row]:
        cur = self.conn.execute(
            """
            SELECT failed_files.*, files.source_path, files.relative_path, files.filename, files.extension
              FROM failed_files
              JOIN files ON files.id = failed_files.file_id
             ORDER BY failed_files.id DESC
             LIMIT ?
            """,
            (limit,),
        )
        return list(cur.fetchall())

    def list_embeddings(self, limit: int = 500) -> list[sqlite3.Row]:
        cur = self.conn.execute(
            """
            SELECT embeddings.*, chunks.chunk_index, chunks.text, files.source_path, files.relative_path
              FROM embeddings
              JOIN chunks ON chunks.id = embeddings.chunk_id
              JOIN files ON files.id = chunks.file_id
             ORDER BY embeddings.id DESC
             LIMIT ?
            """,
            (limit,),
        )
        return list(cur.fetchall())

    def embedding_bytes_total(self) -> int:
        cur = self.conn.execute("SELECT COALESCE(SUM(LENGTH(vector_blob)), 0) AS size_bytes FROM embeddings")
        return int(cur.fetchone()[0] or 0)

    def run_count(self) -> int:
        cur = self.conn.execute("SELECT COUNT(*) FROM runs")
        return int(cur.fetchone()[0])

    def commit(self) -> None:
        self.conn.commit()


class NullLogger:
    def info(self, *args: Any, **kwargs: Any) -> None:  # noqa: D401
        pass

    def warning(self, *args: Any, **kwargs: Any) -> None:  # noqa: D401
        pass

    def error(self, *args: Any, **kwargs: Any) -> None:  # noqa: D401
        pass


class IngestionPipeline:
    def __init__(self, config: PipelineConfig, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self.db = SQLiteIndex(config.db_path)
        self.markitdown = MarkItDown()
        self.embedding_backend = EmbeddingFactory.build(config.embed, config.embed_model, logger)

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    def run(self) -> int:
        if self.config.watch:
            return self._run_watch_loop()
        return self._run_once()

    def _run_watch_loop(self) -> int:
        try:
            while True:
                summary = self.ingest_tree(self.config.input_path)
                if summary.converted > 0 or summary.failed > 0 or summary.duplicates > 0 or summary.placeholders > 0:
                    self.logger.info("watch cycle complete: processed updates written to %s", self.config.db_path)
                time.sleep(self.config.watch_interval)
        except KeyboardInterrupt:
            self.logger.info("watch mode stopped")
            return 0

    def _run_once(self) -> int:
        summary = self.ingest_tree(self.config.input_path)
        return 0 if summary.converted > 0 or summary.duplicates > 0 or summary.failed > 0 or summary.placeholders > 0 else 1

    def ingest_tree(self, input_path: Path) -> Summary:
        source_root = input_path.expanduser().resolve()
        source_infos = self.collect_source_infos(source_root)
        run_id = self.db.start_run(self.config.profile, str(source_root), self.config.watch, self.config.embed, self.config.embed_model or "")
        started_at = time.perf_counter()
        if not source_infos:
            summary = Summary(scanned=0)
            summary = self.finalize_summary(summary, started_at)
            self.write_artifacts([], [], [], summary)
            self.db.finish_run(run_id, summary)
            self.logger.info("no source files found under %s", source_root)
            return summary

        canonical_by_sha = self.canonical_by_hash(source_infos)
        file_id_by_source: dict[str, int] = {}
        current_batch_hashes: set[str] = set()
        manifest_rows: list[dict[str, Any]] = []
        chunk_rows: list[dict[str, Any]] = []
        records: list[IngestRecord] = []
        failed_records: list[IngestRecord] = []
        summary = Summary(scanned=len(source_infos))

        for info in self.plan_sources(source_infos, canonical_by_sha):
            if self.should_skip_existing(info):
                self.logger.info("skip unchanged %s", info.source_path)
                summary = replace(summary, skipped=summary.skipped + 1)
                continue

            if not info.supported:
                record = self.build_failed_record(info, "unsupported extension")
                file_id = self.db.upsert_file(record)
                record = replace(record, file_id=file_id)
                self.db.insert_failed_file(file_id, "validation", record.notes)
                file_id_by_source[record.source_path] = file_id
                records.append(record)
                failed_records.append(record)
                manifest_rows.append(asdict(record))
                summary = replace(summary, skipped=summary.skipped + 1, failed=summary.failed + 1)
                self.logger.warning("unsupported %s", info.source_path)
                continue

            canonical_source = canonical_by_sha[info.sha256]
            if canonical_source != info.source_path:
                duplicate_origin = file_id_by_source.get(canonical_source)
                if duplicate_origin is None:
                    origin_row = self.db.get_file_by_source(canonical_source)
                    duplicate_origin = int(origin_row["id"]) if origin_row else None
                record = self.build_duplicate_record(info, duplicate_origin, canonical_source)
                file_id = self.db.upsert_file(record)
                record = replace(record, file_id=file_id)
                if duplicate_origin is not None:
                    self.db.insert_duplicate_relationship(file_id, duplicate_origin, info.sha256)
                file_id_by_source[record.source_path] = file_id
                records.append(record)
                manifest_rows.append(asdict(record))
                summary = replace(summary, duplicates=summary.duplicates + 1)
                self.logger.info("duplicate %s -> %s", info.source_path, canonical_source)
                continue

            record, chunk_payloads = self.convert_source(info)
            file_id = self.db.upsert_file(record)
            record = replace(record, file_id=file_id)
            file_id_by_source[record.source_path] = file_id
            if record.status == "failed":
                self.db.insert_failed_file(file_id, "conversion", record.notes)
                records.append(record)
                failed_records.append(record)
                manifest_rows.append(asdict(record))
                summary = replace(summary, skipped=summary.skipped + 1, failed=summary.failed + 1)
                continue

            if record.status == "ocr-queued":
                summary = replace(summary, placeholders=summary.placeholders + 1)

            chunk_records = self.store_chunks(file_id, record, chunk_payloads)
            if self.embedding_backend is not None and chunk_records:
                chunk_records = self.store_embeddings(chunk_records)
                summary = replace(summary, embeddings=summary.embeddings + len(chunk_records))

            chunk_rows.extend([asdict(chunk_record) for chunk_record in chunk_records])
            records.append(record)
            manifest_rows.append(asdict(record))
            current_batch_hashes.add(info.sha256)
            summary = replace(summary, converted=summary.converted + 1, chunks=summary.chunks + len(chunk_records))

        summary = self.finalize_summary(summary, started_at)
        self.write_artifacts(manifest_rows, chunk_rows, records, summary)
        self.db.finish_run(run_id, summary)
        self.db.commit()
        return summary

    def collect_source_infos(self, source_root: Path) -> list[SourceInfo]:
        if source_root.is_file():
            paths = [source_root]
        else:
            paths = [path for path in source_root.rglob("*") if path.is_file() and self.include_path(path)]
        source_infos: list[SourceInfo] = []
        for path in sorted(paths, key=lambda item: str(item)):
            relative = path.name if source_root.is_file() else str(path.relative_to(source_root))
            size_bytes = path.stat().st_size
            modified_time = utc_timestamp(path)
            sha256 = sha256_for_file(path)
            extension = path.suffix.lower()
            source_infos.append(
                SourceInfo(
                    source_path=str(path),
                    relative_path=relative,
                    filename=path.name,
                    extension=extension.lstrip("."),
                    size_bytes=size_bytes,
                    modified_time=modified_time,
                    sha256=sha256,
                    supported=extension in SUPPORTED_EXTENSIONS,
                    ocr_candidate=extension in OCR_READY_EXTENSIONS,
                )
            )
        return source_infos

    def include_path(self, path: Path) -> bool:
        return not any(part.startswith(".") for part in path.parts) and path.name != ".gitkeep"

    def canonical_by_hash(self, source_infos: list[SourceInfo]) -> dict[str, str]:
        groups: dict[str, list[str]] = {}
        for info in source_infos:
            if info.supported:
                groups.setdefault(info.sha256, []).append(info.source_path)
        return {sha256: sorted(paths)[0] for sha256, paths in groups.items()}

    def plan_sources(self, source_infos: list[SourceInfo], canonical_by_sha: dict[str, str]) -> list[SourceInfo]:
        def sort_key(info: SourceInfo) -> tuple[int, str]:
            if not info.supported:
                return (2, info.source_path)
            canonical_source = canonical_by_sha[info.sha256]
            return (0 if canonical_source == info.source_path else 1, info.source_path)

        return sorted(source_infos, key=sort_key)

    def should_skip_existing(self, info: SourceInfo) -> bool:
        existing = self.db.get_file_by_source(info.source_path)
        if not existing:
            return False
        return (
            existing["sha256"] == info.sha256
            and int(existing["size_bytes"]) == info.size_bytes
            and existing["modified_time"] == info.modified_time
            and existing["status"] in {"converted", "duplicate", "failed", "ocr-queued"}
        )

    def build_failed_record(self, info: SourceInfo, reason: str) -> IngestRecord:
        return IngestRecord(
            source_path=info.source_path,
            relative_path=info.relative_path,
            filename=info.filename,
            extension=info.extension,
            size_bytes=info.size_bytes,
            modified_time=info.modified_time,
            sha256=info.sha256,
            status="failed",
            markdown_path=str(self.make_markdown_path(info)),
            frontmatter_enabled=self.config.frontmatter,
            notes=reason,
        )

    def build_duplicate_record(self, info: SourceInfo, duplicate_of_file_id: int | None, duplicate_of_path: str) -> IngestRecord:
        return IngestRecord(
            source_path=info.source_path,
            relative_path=info.relative_path,
            filename=info.filename,
            extension=info.extension,
            size_bytes=info.size_bytes,
            modified_time=info.modified_time,
            sha256=info.sha256,
            status="duplicate",
            is_duplicate=True,
            duplicate_of_file_id=duplicate_of_file_id,
            duplicate_of_path=duplicate_of_path,
            markdown_path=str(self.make_markdown_path(info)),
            frontmatter_enabled=self.config.frontmatter,
            notes="duplicate content hash",
        )

    def convert_source(self, info: SourceInfo) -> tuple[IngestRecord, list[str]]:
        markdown_path = self.make_markdown_path(info)
        placeholder_path = self.make_placeholder_path(info)
        raw_text = ""
        notes = ""
        frontmatter_overrides: dict[str, str] = {}
        status = "converted"
        markdown_target = markdown_path
        extension = Path(info.source_path).suffix.lower()
        if extension in {".html", ".htm"}:
            raw_text, frontmatter_overrides = self.clean_html_source(Path(info.source_path))
            if not raw_text.strip():
                status = "failed"
                notes = "html cleanup produced no readable content"
        elif info.source_path.endswith(tuple(OCR_READY_EXTENSIONS)):
            try:
                result = self.markitdown.convert(info.source_path)
                raw_text = getattr(result, "text_content", "") or ""
            except Exception as exc:  # noqa: BLE001
                raw_text = ""
                status = "ocr-queued"
                notes = f"ocr placeholder queued: {exc}"
                markdown_target = placeholder_path
            if not raw_text.strip() and status == "converted":
                status = "ocr-queued"
                notes = "ocr placeholder queued: no extractable text"
                markdown_target = placeholder_path
        else:
            try:
                result = self.markitdown.convert(info.source_path)
                raw_text = getattr(result, "text_content", "") or ""
            except Exception as exc:  # noqa: BLE001
                return (
                    IngestRecord(
                        source_path=info.source_path,
                        relative_path=info.relative_path,
                        filename=info.filename,
                        extension=info.extension,
                        size_bytes=info.size_bytes,
                        modified_time=info.modified_time,
                        sha256=info.sha256,
                        status="failed",
                        markdown_path=str(markdown_path),
                        frontmatter_enabled=self.config.frontmatter,
                        notes=str(exc),
                    ),
                    [],
                )

        markdown_body = normalize_newlines(raw_text).strip()
        if status == "failed":
            return (
                IngestRecord(
                    source_path=info.source_path,
                    relative_path=info.relative_path,
                    filename=info.filename,
                    extension=info.extension,
                    size_bytes=info.size_bytes,
                    modified_time=info.modified_time,
                    sha256=info.sha256,
                    status="failed",
                    markdown_path=str(markdown_target),
                    frontmatter_enabled=self.config.frontmatter,
                    notes=notes,
                ),
                [],
            )
        if status == "ocr-queued":
            placeholder_text = self.render_placeholder(info, notes)
            markdown_target.parent.mkdir(parents=True, exist_ok=True)
            markdown_target.write_text(placeholder_text, encoding="utf-8")
        else:
            markdown_text = self.render_markdown(info, markdown_body, frontmatter_overrides)
            markdown_target.parent.mkdir(parents=True, exist_ok=True)
            markdown_target.write_text(markdown_text, encoding="utf-8")

        chunks = [] if status == "ocr-queued" else chunk_text(markdown_body, self.config.chunk_size)
        record = IngestRecord(
            source_path=info.source_path,
            relative_path=info.relative_path,
            filename=info.filename,
            extension=info.extension,
            size_bytes=info.size_bytes,
            modified_time=info.modified_time,
            sha256=info.sha256,
            status=status,
            markdown_path=str(markdown_target),
            frontmatter_enabled=self.config.frontmatter,
            chunk_count=len(chunks),
            embedded_chunk_count=0,
            ocr_placeholder_path=str(markdown_target) if status == "ocr-queued" else "",
            text_length=len(markdown_body),
            notes=notes,
        )
        return record, chunks

    def render_markdown(self, info: SourceInfo, body: str, frontmatter_overrides: dict[str, str] | None = None) -> str:
        content = body or f"No text content extracted from {info.relative_path}."
        if self.config.frontmatter:
            frontmatter_lines = [
                f"source: {info.relative_path}",
                f"created: {info.modified_time}",
                f"hash: {info.sha256}",
            ]
            for key, value in (frontmatter_overrides or {}).items():
                frontmatter_lines.append(f"{key}: {value}")
            return "---\n" + "\n".join(frontmatter_lines) + f"\n---\n\n{content}\n"
        return f"{content}\n"

    def clean_html_source(self, path: Path) -> tuple[str, dict[str, str]]:
        html_text = path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(html_text, "html.parser")
        for tag_name in ["script", "style", "noscript", "nav", "footer", "aside"]:
            for tag in soup.find_all(tag_name):
                tag.decompose()
        title = (soup.title.get_text(" ", strip=True) if soup.title else "").strip()
        description = ""
        meta_description = soup.find("meta", attrs={"name": re.compile("description", re.I)})
        if meta_description and meta_description.get("content"):
            description = str(meta_description["content"]).strip()
        readable_text = soup.get_text("\n", strip=True)
        cleaned_lines = [line.strip() for line in readable_text.splitlines() if line.strip()]
        cleaned_text = "\n".join(cleaned_lines)
        overrides: dict[str, str] = {"content_mode": "rae-html"}
        if title:
            overrides["title"] = title
        if description:
            overrides["description"] = description
        return cleaned_text, overrides

    def finalize_summary(self, summary: Summary, started_at: float) -> Summary:
        duration_seconds = max(time.perf_counter() - started_at, 0.0001)
        source_bytes = sum(info.size_bytes for info in self.collect_source_infos(self.config.input_path))
        output_bytes = self.directory_size(self.config.output_root)
        db_bytes = self.config.db_path.stat().st_size if self.config.db_path.exists() else 0
        embedding_bytes = self.db.embedding_bytes_total()
        return replace(
            summary,
            duration_seconds=duration_seconds,
            source_bytes=source_bytes,
            output_bytes=output_bytes,
            db_bytes=db_bytes,
            embedding_bytes=embedding_bytes,
        )

    def directory_size(self, path: Path) -> int:
        if not path.exists():
            return 0
        total = 0
        for file_path in path.rglob("*"):
            if file_path.is_file():
                total += file_path.stat().st_size
        return total

    def render_placeholder(self, info: SourceInfo, notes: str) -> str:
        return "\n".join(
            [
                "# OCR Placeholder",
                "",
                f"Source: {info.relative_path}",
                f"Reason: {notes}",
                "",
                "This file is queued for a future OCR pass.",
                "",
            ]
        )

    def make_markdown_path(self, info: SourceInfo) -> Path:
        return self.config.output_root / "markdown" / Path(*[safe_part(part) for part in Path(info.relative_path).parts]).with_name(f"{safe_part(Path(info.relative_path).name)}.md")

    def make_placeholder_path(self, info: SourceInfo) -> Path:
        return self.config.output_root / "ocr_queue" / Path(*[safe_part(part) for part in Path(info.relative_path).parts]).with_name(f"{safe_part(Path(info.relative_path).name)}.md")

    def store_chunks(self, file_id: int, record: IngestRecord, chunk_bodies: list[str]) -> list[ChunkRecord]:
        chunk_records: list[ChunkRecord] = []
        for index, chunk_body in enumerate(chunk_bodies, start=1):
            chunk_hash = hashlib.sha256(chunk_body.encode("utf-8")).hexdigest()
            chunk_id = self.db.insert_chunk(file_id, index, chunk_hash, len(chunk_body), chunk_body)
            chunk_records.append(
                ChunkRecord(
                    chunk_id=chunk_id,
                    file_id=file_id,
                    file_sha256=record.sha256,
                    source_path=record.source_path,
                    relative_path=record.relative_path,
                    markdown_path=record.markdown_path,
                    chunk_index=index,
                    chunk_hash=chunk_hash,
                    char_length=len(chunk_body),
                    text=chunk_body,
                    embedding_id=None,
                    embedding_model="",
                    embedding_dims=0,
                )
            )
        return chunk_records

    def store_embeddings(self, chunk_records: list[ChunkRecord]) -> list[ChunkRecord]:
        if self.embedding_backend is None:
            return chunk_records
        updated: list[ChunkRecord] = []
        for chunk_record in chunk_records:
            vector = self.embedding_backend.embed(chunk_record.text)
            embedding_id = self.db.insert_embedding(chunk_record.chunk_id, self.embedding_backend.name, self.embedding_backend.dimensions, vector)
            updated.append(
                replace(
                    chunk_record,
                    embedding_id=embedding_id,
                    embedding_model=self.embedding_backend.name,
                    embedding_dims=self.embedding_backend.dimensions,
                )
            )
        return updated

    def write_artifacts(self, manifest_rows: list[dict[str, Any]], chunk_rows: list[dict[str, Any]], records: list[IngestRecord], summary: Summary) -> None:
        self.config.output_root.mkdir(parents=True, exist_ok=True)
        write_csv(self.config.output_root / "MANIFEST.csv", manifest_rows)
        write_json(self.config.output_root / "MANIFEST.json", manifest_rows)
        write_jsonl(self.config.output_root / "chunks.jsonl", chunk_rows)
        write_report(self.config.log_dir / "conversion_report.md", summary, records)


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def chunk_text(text: str, chunk_size: int) -> list[str]:
    cleaned = normalize_newlines(text).strip()
    if not cleaned:
        return []
    paragraphs = [part.strip() for part in cleaned.split("\n\n") if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = paragraph if not current else f"{current}\n\n{paragraph}"
        if len(candidate) <= chunk_size:
            current = candidate
            continue
        if current:
            chunks.append(current)
            current = ""
        if len(paragraph) <= chunk_size:
            current = paragraph
            continue
        for line in paragraph.split("\n"):
            line_candidate = line if not current else f"{current}\n{line}"
            if len(line_candidate) <= chunk_size:
                current = line_candidate
            else:
                if current:
                    chunks.append(current)
                current = line
    if current:
        chunks.append(current)
    return chunks


def sha256_for_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_timestamp(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def safe_part(name: str) -> str:
    cleaned = SAFE_PART_RE.sub("_", name).strip("._")
    return cleaned or "untitled"


def build_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"markitdown_lab.{log_path.name}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    return logger


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False))
            handle.write("\n")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_report(path: Path, summary: Summary, records: list[IngestRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    failed = [record for record in records if record.status == "failed"]
    duplicates = [record for record in records if record.is_duplicate]
    placeholders = [record for record in records if record.status == "ocr-queued"]
    lines = [
        "# Conversion Report",
        "",
        f"- scanned: {summary.scanned}",
        f"- converted: {summary.converted}",
        f"- skipped: {summary.skipped}",
        f"- failed: {summary.failed}",
        f"- duplicates: {summary.duplicates}",
        f"- placeholders: {summary.placeholders}",
        f"- chunks: {summary.chunks}",
        f"- embeddings: {summary.embeddings}",
        "",
        "## Failed Files",
        "",
    ]
    if failed:
        lines.extend(["| source | reason |", "| --- | --- |"])
        for record in failed:
            lines.append(f"| {record.source_path} | {record.notes or record.status} |")
    else:
        lines.append("None")
    lines.extend(["", "## Duplicate Files", ""])
    if duplicates:
        lines.extend(["| source | duplicate_of | sha256 |", "| --- | --- | --- |"])
        for record in duplicates:
            lines.append(f"| {record.source_path} | {record.duplicate_of_path} | {record.sha256} |")
    else:
        lines.append("None")
    lines.extend(["", "## OCR Queue", ""])
    if placeholders:
        lines.extend(["| source | placeholder |", "| --- | --- |"])
        for record in placeholders:
            lines.append(f"| {record.source_path} | {record.ocr_placeholder_path} |")
    else:
        lines.append("None")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def resolve_input_path(args: argparse.Namespace) -> Path:
    if args.input_path:
        return Path(args.input_path)
    return Path("input/dropbox" if args.watch else "input")


def build_config(args: argparse.Namespace) -> PipelineConfig:
    profile = args.profile
    defaults = PROFILE_PRESETS[profile]
    frontmatter = defaults["frontmatter"] or args.frontmatter
    embed = defaults["embed"] or args.embed
    chunk_size = defaults["chunk_size"]
    input_path = resolve_input_path(args).expanduser().resolve()
    output_root = Path(args.output_dir).expanduser().resolve()
    db_path = Path(args.db_path or (output_root / "index.db")).expanduser().resolve()
    log_dir = Path(args.log_dir).expanduser().resolve()
    return PipelineConfig(
        input_path=input_path,
        output_root=output_root,
        db_path=db_path,
        log_dir=log_dir,
        profile=profile,
        frontmatter=frontmatter,
        embed=embed,
        embed_model=args.embed_model,
        chunk_size=chunk_size,
        watch=args.watch,
        watch_interval=args.watch_interval,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MarkItDown ingestion pipeline.")
    parser.add_argument("input_path", nargs="?", help="File or folder to ingest")
    parser.add_argument("output_dir", nargs="?", default="output", help="Folder for generated artifacts")
    parser.add_argument("--db-path", default=None, help="SQLite index path")
    parser.add_argument("--log-dir", default="logs", help="Folder for run logs")
    parser.add_argument("--watch", action="store_true", help="Watch input/dropbox for new files")
    parser.add_argument("--watch-interval", type=float, default=DEFAULT_WATCH_INTERVAL, help="Polling interval in seconds for watch mode")
    parser.add_argument("--embed", action="store_true", help="Generate local embeddings for chunks")
    parser.add_argument("--embed-model", default=None, help="Optional local sentence-transformers model name or path")
    parser.add_argument("--profile", choices=sorted(PROFILE_PRESETS.keys()), default="archive", help="Ingestion profile")
    parser.add_argument("--frontmatter", action="store_true", help="Force YAML frontmatter in Markdown outputs")
    parser.add_argument("--frontmatter-off", action="store_true", help="Disable YAML frontmatter even for ai-ready profile")
    return parser.parse_args(argv)


def run(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = build_config(args)
    if args.frontmatter_off:
        config = replace(config, frontmatter=False)
    log_path = config.log_dir / f"convert-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log"
    logger = build_logger(log_path)
    logger.info("profile=%s watch=%s embed=%s db=%s", config.profile, config.watch, config.embed, config.db_path)
    pipeline = IngestionPipeline(config, logger)
    try:
        return pipeline.run()
    finally:
        pipeline.close()


def main(argv: list[str] | None = None) -> int:
    return run(argv)


if __name__ == "__main__":
    raise SystemExit(main())
