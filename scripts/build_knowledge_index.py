#!/usr/bin/env python3
"""
Build RAG knowledge index from PDFs under data/knowledge/raw.
"""

from __future__ import annotations

from dataclasses import asdict
import argparse
import json
from pathlib import Path
import sys
from typing import List


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rag.indexer import (  # noqa: E402
    build_chunks_from_raw,
    build_manifest,
    write_chunks_jsonl,
    write_manifest,
)
from src.rag.retriever import HashEmbeddingFunction  # noqa: E402


def _ensure_chroma() -> object:
    try:
        import chromadb
    except ImportError as exc:
        raise RuntimeError("chromadb is required to build vector index") from exc
    return chromadb


def _rebuild_chroma(chroma_dir: Path, collection_name: str, rows: List[dict]) -> None:
    chroma = _ensure_chroma()
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chroma.PersistentClient(path=str(chroma_dir))

    existing = [c.name for c in client.list_collections()]
    if collection_name in existing:
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        embedding_function=HashEmbeddingFunction(),
    )
    if not rows:
        return

    batch_size = 200
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        collection.add(
            ids=[r["chunk_id"] for r in batch],
            documents=[r["text"] for r in batch],
            metadatas=[
                {
                    "chunk_id": r["chunk_id"],
                    "source_file": r["source_file"],
                    "page": int(r["page"]),
                    "content_type": r["content_type"],
                    "topics": "|".join(r["topics"]),
                    "difficulty_tag": r["difficulty_tag"],
                }
                for r in batch
            ],
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build VirtualSP RAG knowledge index")
    parser.add_argument("--raw-dir", default=str(ROOT / "data" / "knowledge" / "raw"))
    parser.add_argument("--index-dir", default=str(ROOT / "data" / "knowledge" / "index"))
    parser.add_argument("--collection", default="knowledge_chunks")
    parser.add_argument("--min-tokens", type=int, default=400)
    parser.add_argument("--max-tokens", type=int, default=700)
    parser.add_argument("--overlap", type=int, default=100)
    args = parser.parse_args()

    raw_dir = Path(args.raw_dir)
    index_dir = Path(args.index_dir)
    chroma_dir = index_dir / "chroma"
    chunks_file = index_dir / "chunks.jsonl"
    manifest_file = index_dir / "knowledge_manifest.json"

    chunks, source_hashes = build_chunks_from_raw(
        raw_dir=raw_dir,
        min_tokens=args.min_tokens,
        max_tokens=args.max_tokens,
        overlap_tokens=args.overlap,
    )
    rows = [asdict(chunk) for chunk in chunks]
    chunk_count = write_chunks_jsonl(chunks, chunks_file)
    _rebuild_chroma(chroma_dir=chroma_dir, collection_name=args.collection, rows=rows)

    manifest = build_manifest(chunks=chunks, source_hashes=source_hashes)
    write_manifest(manifest=manifest, output_path=manifest_file)

    print(
        json.dumps(
            {
                "status": "ok",
                "raw_dir": str(raw_dir),
                "index_dir": str(index_dir),
                "chunk_count": chunk_count,
                "documents_indexed": len(source_hashes),
                "corpus_digest": manifest.get("corpus_digest"),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

