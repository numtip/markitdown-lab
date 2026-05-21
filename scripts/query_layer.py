#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from array import array
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from ingest_pipeline import HashEmbeddingBackend, SentenceTransformerBackend, SQLiteIndex


@dataclass(frozen=True)
class SearchHit:
    score: float
    chunk_id: int
    file_id: int
    source_path: str
    relative_path: str
    filename: str
    extension: str
    status: str
    is_duplicate: bool
    duplicate_of_file_id: int | None
    markdown_path: str
    chunk_index: int
    chunk_hash: str
    char_length: int
    text: str
    embedding_model: str
    embedding_dims: int


class QueryService:
    def __init__(self, db_path: Path, embed_model: str | None = None) -> None:
        self.db = SQLiteIndex(db_path)
        self.embed_model = embed_model
        self.embedding_backend = self._resolve_backend()

    def close(self) -> None:
        self.db.close()

    def _resolve_backend(self) -> HashEmbeddingBackend | SentenceTransformerBackend | None:
        if self.db.run_count() == 0:
            return HashEmbeddingBackend()
        if self.embed_model:
            try:
                return SentenceTransformerBackend(self.embed_model)
            except Exception:
                return HashEmbeddingBackend()
        cur = self.db.conn.execute("SELECT model_name FROM embeddings ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if not row:
            return HashEmbeddingBackend()
        model_name = row["model_name"]
        if model_name == "hash-embedding-v1":
            return HashEmbeddingBackend()
        try:
            return SentenceTransformerBackend(model_name)
        except Exception:
            return HashEmbeddingBackend()

    def _query_vector(self, text: str) -> list[float]:
        backend = self.embedding_backend or HashEmbeddingBackend()
        return backend.embed(text)

    def search(
        self,
        query_text: str,
        limit: int = 10,
        extension: str | None = None,
        status: str | None = None,
        filename_contains: str | None = None,
        include_duplicates: bool = False,
        min_size: int | None = None,
        max_size: int | None = None,
    ) -> list[SearchHit]:
        query_vector = self._query_vector(query_text)
        filters: list[str] = ["embeddings.vector_blob IS NOT NULL"]
        params: list[Any] = []
        if not include_duplicates:
            filters.append("COALESCE(files.is_duplicate, 0) = 0")
        if extension:
            filters.append("files.extension = ?")
            params.append(extension.lstrip(".").lower())
        if status:
            filters.append("files.status = ?")
            params.append(status)
        if filename_contains:
            filters.append("files.filename LIKE ?")
            params.append(f"%{filename_contains}%")
        if min_size is not None:
            filters.append("files.size_bytes >= ?")
            params.append(min_size)
        if max_size is not None:
            filters.append("files.size_bytes <= ?")
            params.append(max_size)

        where_clause = " AND ".join(filters)
        rows = self.db.conn.execute(
            f"""
            SELECT
                chunks.id AS chunk_id,
                chunks.file_id,
                chunks.chunk_index,
                chunks.chunk_hash,
                chunks.char_length,
                chunks.text,
                embeddings.model_name,
                embeddings.dims,
                embeddings.vector_blob,
                files.source_path,
                files.relative_path,
                files.filename,
                files.extension,
                files.status,
                files.is_duplicate,
                files.duplicate_of_file_id,
                files.markdown_path
            FROM chunks
            JOIN files ON files.id = chunks.file_id
            LEFT JOIN embeddings ON embeddings.chunk_id = chunks.id
            WHERE {where_clause}
            ORDER BY chunks.id DESC
            """,
            params,
        ).fetchall()

        scored: list[SearchHit] = []
        for row in rows:
            vector_blob = row["vector_blob"]
            if not vector_blob:
                continue
            vector = self._blob_to_vector(vector_blob)
            score = cosine_similarity(query_vector, vector)
            if math.isnan(score):
                continue
            scored.append(
                SearchHit(
                    score=score,
                    chunk_id=int(row["chunk_id"]),
                    file_id=int(row["file_id"]),
                    source_path=row["source_path"],
                    relative_path=row["relative_path"],
                    filename=row["filename"],
                    extension=row["extension"],
                    status=row["status"],
                    is_duplicate=bool(row["is_duplicate"]),
                    duplicate_of_file_id=row["duplicate_of_file_id"],
                    markdown_path=row["markdown_path"],
                    chunk_index=int(row["chunk_index"]),
                    chunk_hash=row["chunk_hash"],
                    char_length=int(row["char_length"]),
                    text=row["text"],
                    embedding_model=row["model_name"] or "",
                    embedding_dims=int(row["dims"] or 0),
                )
            )

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]

    def _blob_to_vector(self, blob: bytes) -> list[float]:
        values = array("f")
        values.frombytes(blob)
        return list(values)

    def list_files(self, limit: int = 500) -> list[sqlite3.Row]:
        return self.db.list_files(limit)

    def list_chunks(self, limit: int = 500) -> list[sqlite3.Row]:
        return self.db.list_chunks(limit)

    def list_failures(self, limit: int = 200) -> list[sqlite3.Row]:
        return self.db.list_failures(limit)

    def list_runs(self, limit: int = 50) -> list[sqlite3.Row]:
        return self.db.list_runs(limit)

    def list_embeddings(self, limit: int = 200) -> list[sqlite3.Row]:
        return self.db.list_embeddings(limit)

    def db_summary(self) -> dict[str, Any]:
        files_count = int(self.db.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0])
        chunks_count = int(self.db.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
        embeddings_count = int(self.db.conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0])
        failed_count = int(self.db.conn.execute("SELECT COUNT(*) FROM failed_files").fetchone()[0])
        run_count = self.db.run_count()
        return {
            "files": files_count,
            "chunks": chunks_count,
            "embeddings": embeddings_count,
            "failed": failed_count,
            "runs": run_count,
            "embedding_bytes": self.db.embedding_bytes_total(),
            "db_bytes": self.db.db_path.stat().st_size if self.db.db_path.exists() else 0,
        }

    def embedding_preview(self, chunk_id: int, limit: int = 12) -> dict[str, Any] | None:
        row = self.db.conn.execute(
            """
            SELECT embeddings.*, chunks.text, files.source_path, files.relative_path
              FROM embeddings
              JOIN chunks ON chunks.id = embeddings.chunk_id
              JOIN files ON files.id = chunks.file_id
             WHERE embeddings.chunk_id = ?
            """,
            (chunk_id,),
        ).fetchone()
        if not row:
            return None
        values = self._blob_to_vector(row["vector_blob"])
        preview = values[:limit]
        norm = math.sqrt(sum(value * value for value in values))
        return {
            "chunk_id": int(row["chunk_id"]),
            "model_name": row["model_name"],
            "dims": int(row["dims"]),
            "preview": preview,
            "norm": norm,
            "source_path": row["source_path"],
            "relative_path": row["relative_path"],
            "text": row["text"],
        }


def cosine_similarity(left: Iterable[float], right: Iterable[float]) -> float:
    left_values = list(left)
    right_values = list(right)
    if len(left_values) != len(right_values):
        return float("nan")
    dot = sum(a * b for a, b in zip(left_values, right_values))
    left_norm = math.sqrt(sum(value * value for value in left_values)) or 1.0
    right_norm = math.sqrt(sum(value * value for value in right_values)) or 1.0
    return dot / (left_norm * right_norm)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Query the local MarkItDown ingestion index.")
    parser.add_argument("--db-path", default="output/index.db")
    parser.add_argument("--query", default="")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--extension", default=None)
    parser.add_argument("--status", default=None)
    parser.add_argument("--filename-contains", default=None)
    parser.add_argument("--include-duplicates", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--embed-model", default=None)
    parser.add_argument("--summary", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    service = QueryService(Path(args.db_path), embed_model=args.embed_model)
    try:
        if args.summary:
            print(json.dumps(service.db_summary(), indent=2))
            return 0
        if args.query:
            results = service.search(
                args.query,
                limit=args.limit,
                extension=args.extension,
                status=args.status,
                filename_contains=args.filename_contains,
                include_duplicates=args.include_duplicates,
            )
            if args.json:
                print(json.dumps([asdict(result) for result in results], indent=2, ensure_ascii=False))
            else:
                for result in results:
                    print(f"{result.score:.4f}\t{result.relative_path}\tchunk {result.chunk_index}\t{result.text[:120].replace(chr(10), ' ')}")
            return 0
        print(json.dumps(service.db_summary(), indent=2))
        return 0
    finally:
        service.close()


if __name__ == "__main__":
    raise SystemExit(main())
