"""
Helpers for building an ephemeral retriever from user-provided corpus files.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable, List, Tuple

from .indexer import chunk_text, extract_pdf_pages, infer_content_type, infer_difficulty_tag, infer_topics
from .retriever import HybridRetriever


SUPPORTED_CORPUS_EXTENSIONS = {".pdf", ".txt", ".md", ".rst", ".json", ".csv", ".log"}


def _read_text_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_bytes().decode("utf-8", errors="ignore")


def _extract_pages(path: Path) -> List[Tuple[int, str]]:
    if path.suffix.lower() == ".pdf":
        return extract_pdf_pages(path)

    text = _read_text_file(path).strip()
    if not text:
        return []
    return [(1, text)]


def _resolve_corpus_paths(corpus_paths: Iterable[str]) -> List[Path]:
    resolved: List[Path] = []
    for raw in corpus_paths:
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = (Path.cwd() / candidate).resolve()
        else:
            candidate = candidate.resolve()

        if not candidate.exists():
            raise ValueError(f"Corpus file not found: {raw}")
        if not candidate.is_file():
            raise ValueError(f"Corpus path must be a file: {raw}")
        if candidate.suffix.lower() not in SUPPORTED_CORPUS_EXTENSIONS:
            raise ValueError(
                f"Unsupported corpus file type for '{raw}'. "
                f"Supported: {', '.join(sorted(SUPPORTED_CORPUS_EXTENSIONS))}"
            )

        resolved.append(candidate)
    return resolved


def build_ephemeral_retriever(
    corpus_paths: List[str],
    base_dir: Path,
    top_k: int = 4,
    min_score: float = 0.15,
) -> HybridRetriever:
    """
    Build a temporary retriever from user-provided corpus files.
    """
    normalized_paths = _resolve_corpus_paths(corpus_paths)
    if not normalized_paths:
        raise ValueError("At least one corpus file path is required.")

    rows: List[dict] = []
    for file_path in normalized_paths:
        content_type = infer_content_type(file_path.name)
        for page_num, page_text in _extract_pages(file_path):
            if not page_text.strip():
                continue
            chunks = chunk_text(page_text)
            for chunk_idx, chunk in enumerate(chunks):
                chunk_hash = hashlib.sha256(
                    f"{file_path}:{page_num}:{chunk_idx}:{chunk}".encode("utf-8")
                ).hexdigest()[:16]
                rows.append(
                    {
                        "chunk_id": f"user-{file_path.stem}-p{page_num}-c{chunk_idx}-{chunk_hash}",
                        "source_file": file_path.name,
                        "page": page_num,
                        "content_type": content_type,
                        "topics": infer_topics(chunk),
                        "difficulty_tag": infer_difficulty_tag(chunk),
                        "text": chunk,
                    }
                )

    if not rows:
        raise ValueError("No readable text was found in the provided corpus files.")

    index_dir = base_dir / "index"
    index_dir.mkdir(parents=True, exist_ok=True)
    chunks_path = index_dir / "chunks.jsonl"
    with chunks_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")

    return HybridRetriever(
        base_dir=str(base_dir),
        enabled=True,
        top_k=top_k,
        min_score=min_score,
    )
