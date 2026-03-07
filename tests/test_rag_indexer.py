import os
from pathlib import Path

import pytest

from src.rag.indexer import build_chunks_from_raw, build_manifest


@pytest.mark.skipif(
    os.getenv("RUN_RAG_PDF_TESTS", "0") != "1",
    reason="Set RUN_RAG_PDF_TESTS=1 to run heavy PDF ingestion test.",
)
def test_parse_all_raw_pdfs_and_manifest_is_deterministic():
    root = Path(__file__).resolve().parents[1]
    raw_dir = root / "data" / "knowledge" / "raw"
    assert raw_dir.exists()
    assert len(list(raw_dir.glob("*.pdf"))) >= 4

    chunks_a, hashes_a = build_chunks_from_raw(raw_dir=raw_dir)
    chunks_b, hashes_b = build_chunks_from_raw(raw_dir=raw_dir)

    assert len(chunks_a) > 0
    assert hashes_a == hashes_b

    manifest_a = build_manifest(chunks_a, hashes_a)
    manifest_b = build_manifest(chunks_b, hashes_b)
    assert manifest_a["chunk_count"] > 0
    assert manifest_a["corpus_digest"] == manifest_b["corpus_digest"]
    assert manifest_a["sources"] == manifest_b["sources"]

