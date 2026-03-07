"""
Offline knowledge ingestion and indexing for RAG.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from typing import Dict, Iterable, List, Tuple

from .schemas import KnowledgeChunk


TOPIC_KEYWORDS = {
    "motor_systems": ["motor", "corticospinal", "weakness", "hemiparesis", "upper motor neuron"],
    "brainstem": ["brainstem", "medulla", "pons", "midbrain", "wallenberg"],
    "stroke": ["stroke", "ischemia", "infarct", "thrombolysis", "mca", "tia"],
    "sensory": ["sensory", "numbness", "paresthesia", "proprioception"],
    "cranial_nerves": ["cranial nerve", "dysphagia", "diplopia", "facial droop", "dysarthria"],
    "localization": ["localization", "lesion", "crossed findings", "territory"],
}


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _tokenize_words(text: str) -> List[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def infer_content_type(file_name: str) -> str:
    name = file_name.lower()
    if "nejm" in name or "journal" in name or "cpc" in name:
        return "journal"
    if "module" in name or "tutorial" in name or "course" in name:
        return "lecture"
    return "article"


def infer_topics(text: str) -> List[str]:
    lowered = text.lower()
    matched: List[str] = []
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            matched.append(topic)
    return matched or ["general_neurology"]


def infer_difficulty_tag(text: str) -> str:
    lowered = text.lower()
    if any(term in lowered for term in ["board-style", "differential diagnosis", "localization", "pathophysiology"]):
        return "advanced"
    if any(term in lowered for term in ["clinical", "case", "exam", "history"]):
        return "intermediate"
    return "basic"


def chunk_text(text: str, min_tokens: int = 400, max_tokens: int = 700, overlap_tokens: int = 100) -> List[str]:
    """
    Chunk text in token windows. Defaults satisfy 400-700 tokens with overlap.
    """
    if min_tokens < 1 or max_tokens < min_tokens:
        raise ValueError("Invalid chunk token bounds")
    if overlap_tokens >= min_tokens:
        raise ValueError("Overlap must be smaller than min_tokens")

    words = _tokenize_words(text)
    if not words:
        return []

    step = min_tokens - overlap_tokens
    chunks: List[str] = []
    i = 0
    n = len(words)

    while i < n:
        end = min(i + max_tokens, n)
        if end - i < min_tokens and i != 0:
            # Merge short trailing tail into previous chunk for better context quality.
            tail = " ".join(words[i:end]).strip()
            if tail:
                chunks[-1] = f"{chunks[-1]} {tail}".strip()
            break
        chunk = " ".join(words[i:end]).strip()
        if chunk:
            chunks.append(chunk)
        i += step

    return chunks


def extract_pdf_pages(pdf_path: Path) -> List[Tuple[int, str]]:
    """
    Extract per-page text from PDF. Returns 1-based page indices.
    """
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required for PDF ingestion") from exc

    reader = PdfReader(str(pdf_path))
    pages: List[Tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((idx, text))
    return pages


def build_chunks_from_raw(
    raw_dir: Path,
    min_tokens: int = 400,
    max_tokens: int = 700,
    overlap_tokens: int = 100,
) -> Tuple[List[KnowledgeChunk], Dict[str, str]]:
    """
    Parse all PDFs in raw_dir and produce normalized chunks + source hashes.
    """
    if not raw_dir.exists():
        return [], {}

    chunks: List[KnowledgeChunk] = []
    source_hashes: Dict[str, str] = {}

    for file_path in sorted(raw_dir.glob("*.pdf")):
        source_hashes[file_path.name] = _sha256_bytes(file_path.read_bytes())
        content_type = infer_content_type(file_path.name)
        for page_num, page_text in extract_pdf_pages(file_path):
            page_chunks = chunk_text(
                page_text,
                min_tokens=min_tokens,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
            )
            for idx, chunk_text_value in enumerate(page_chunks):
                chunk_hash = _sha256_bytes(
                    f"{file_path.name}:{page_num}:{idx}:{chunk_text_value}".encode("utf-8")
                )[:16]
                topics = infer_topics(chunk_text_value)
                chunk = KnowledgeChunk(
                    chunk_id=f"{file_path.stem}-p{page_num}-c{idx}-{chunk_hash}",
                    source_file=file_path.name,
                    page=page_num,
                    content_type=content_type,
                    topics=topics,
                    difficulty_tag=infer_difficulty_tag(chunk_text_value),
                    text=chunk_text_value,
                )
                chunks.append(chunk)

    return chunks, source_hashes


def write_chunks_jsonl(chunks: Iterable[KnowledgeChunk], output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output_path.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            payload = asdict(chunk)
            handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")
            count += 1
    return count


def build_manifest(chunks: List[KnowledgeChunk], source_hashes: Dict[str, str]) -> dict:
    sorted_sources = [{"file": name, "sha256": source_hashes[name]} for name in sorted(source_hashes)]
    chunk_ids = sorted(c.chunk_id for c in chunks)
    corpus_digest = _sha256_bytes("\n".join(chunk_ids).encode("utf-8")) if chunk_ids else ""
    manifest = {
        "sources": sorted_sources,
        "chunk_count": len(chunks),
        "corpus_digest": corpus_digest,
        "schema_version": 1,
    }
    return manifest


def write_manifest(manifest: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")

