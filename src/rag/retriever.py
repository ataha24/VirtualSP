"""
Hybrid retriever backed by Chroma vectors with keyword rerank fallback.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import hashlib
from typing import Dict, List, Optional

from .schemas import RetrievedKnowledge


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def _keyword_overlap_score(query: str, content: str) -> float:
    q = set(_tokenize(query))
    if not q:
        return 0.0
    c = set(_tokenize(content))
    if not c:
        return 0.0
    return len(q & c) / float(len(q))


class HashEmbeddingFunction:
    """
    Deterministic embedding without remote downloads.
    """

    def __init__(self, dim: int = 256):
        self.dim = dim

    def name(self) -> str:
        return f"virtualsp-hash-{self.dim}"

    def is_legacy(self) -> bool:
        return True

    def __call__(self, input: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = _tokenize(text)
            if not tokens:
                vectors.append(vec)
                continue
            for token in tokens:
                digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
                idx = int(digest[:8], 16) % self.dim
                vec[idx] += 1.0
            norm = sum(v * v for v in vec) ** 0.5
            if norm > 0:
                vec = [v / norm for v in vec]
            vectors.append(vec)
        return vectors


class HybridRetriever:
    """
    Contract:
    - Vector retrieval from Chroma
    - Keyword rerank and fallback from local chunks.jsonl
    """

    COLLECTION_NAME = "knowledge_chunks"

    def __init__(
        self,
        base_dir: Optional[str] = None,
        top_k: int = 4,
        min_score: float = 0.15,
        enabled: bool = True,
    ):
        self.enabled = enabled
        self.top_k = top_k
        self.min_score = min_score

        root = Path(base_dir or Path(__file__).resolve().parents[2] / "data" / "knowledge")
        self.base_dir = root
        self.chroma_dir = root / "index" / "chroma"
        self.chunks_path = root / "index" / "chunks.jsonl"
        self.manifest_path = root / "index" / "knowledge_manifest.json"

        self._chunks: List[dict] = []
        self._collection = None
        self._status: Dict[str, object] = {
            "enabled": enabled,
            "vector_ready": False,
            "chunks_loaded": 0,
            "manifest_present": self.manifest_path.exists(),
            "documents_indexed": 0,
            "last_build_digest": None,
        }
        self._load_local_chunks()
        self._init_vector_collection()
        self._load_manifest_status()

    def _load_manifest_status(self) -> None:
        if not self.manifest_path.exists():
            return
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            self._status["documents_indexed"] = len(manifest.get("sources", []))
            self._status["last_build_digest"] = manifest.get("corpus_digest")
        except Exception:
            return

    def _load_local_chunks(self) -> None:
        if not self.chunks_path.exists():
            self._chunks = []
            self._status["chunks_loaded"] = 0
            return
        rows: List[dict] = []
        with self.chunks_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        self._chunks = rows
        self._status["chunks_loaded"] = len(rows)

    def _init_vector_collection(self) -> None:
        if not self.enabled:
            return
        try:
            import chromadb
        except Exception:
            self._collection = None
            return

        if not self.chroma_dir.exists():
            self._collection = None
            return

        client = chromadb.PersistentClient(path=str(self.chroma_dir))
        self._collection = client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=HashEmbeddingFunction(),
        )
        self._status["vector_ready"] = True

    def get_status(self) -> Dict[str, object]:
        return dict(self._status)

    def _passes_filters(self, row: dict, context_filters: Optional[dict]) -> bool:
        if not context_filters:
            return True

        text = (row.get("text") or "").lower()
        topics = row.get("topics") or []
        if isinstance(topics, str):
            topics = [t for t in topics.split("|") if t]

        localization = context_filters.get("localization")
        if localization and localization.lower().replace("_", " ") not in text:
            # For localization, allow related-topic chunks if explicit mention absent.
            if "localization" not in topics and "stroke" not in topics:
                return False

        diagnosis_family = context_filters.get("diagnosis_family")
        if diagnosis_family and diagnosis_family.lower() not in text:
            if diagnosis_family.lower() not in " ".join(topics):
                return False

        difficulty = context_filters.get("difficulty")
        if isinstance(difficulty, int):
            if difficulty >= 7 and row.get("difficulty_tag") == "basic":
                return False

        intent = context_filters.get("intent")
        if intent and intent == "timeline":
            if "onset" not in text and "timeline" not in text and "sudden" not in text and "gradual" not in text:
                return False

        return True

    def _vector_query(self, query: str, top_k: int) -> List[RetrievedKnowledge]:
        if not self._collection:
            return []
        try:
            result = self._collection.query(
                query_texts=[query],
                n_results=max(top_k * 3, top_k),
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            return []

        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        rows: List[RetrievedKnowledge] = []

        for doc, meta, dist in zip(docs, metas, distances):
            meta = meta or {}
            score = 1.0 - float(dist or 0.0)
            topics = meta.get("topics") or []
            if isinstance(topics, str):
                topics = [t for t in topics.split("|") if t]
            rows.append(
                RetrievedKnowledge(
                    content=doc or "",
                    score=score,
                    source_file=str(meta.get("source_file", "unknown")),
                    page=int(meta.get("page", 0)),
                    chunk_id=str(meta.get("chunk_id", "unknown")),
                    topics=topics,
                )
            )
        return rows

    def _keyword_fallback(self, query: str, top_k: int, context_filters: Optional[dict]) -> List[RetrievedKnowledge]:
        scored: List[RetrievedKnowledge] = []
        for row in self._chunks:
            if not self._passes_filters(row, context_filters):
                continue
            score = _keyword_overlap_score(query, row.get("text", ""))
            if score <= 0:
                continue
            topics = row.get("topics") or []
            if isinstance(topics, str):
                topics = [t for t in topics.split("|") if t]
            scored.append(
                RetrievedKnowledge(
                    content=row.get("text", ""),
                    score=score,
                    source_file=str(row.get("source_file", "unknown")),
                    page=int(row.get("page", 0)),
                    chunk_id=str(row.get("chunk_id", "unknown")),
                    topics=topics,
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        context_filters: Optional[dict] = None,
    ) -> List[RetrievedKnowledge]:
        if not self.enabled:
            return []

        k = top_k or self.top_k
        vector_hits = self._vector_query(query=query, top_k=k)

        # Combine vector + keyword rerank score.
        merged: List[RetrievedKnowledge] = []
        for hit in vector_hits:
            pseudo_row = {
                "text": hit.content,
                "topics": hit.topics,
                "difficulty_tag": "intermediate",
            }
            if not self._passes_filters(pseudo_row, context_filters):
                continue
            kw = _keyword_overlap_score(query, hit.content)
            hit.score = (0.8 * hit.score) + (0.2 * kw)
            if hit.score >= self.min_score:
                merged.append(hit)

        if not merged:
            return self._keyword_fallback(query=query, top_k=k, context_filters=context_filters)

        merged.sort(key=lambda item: item.score, reverse=True)
        return merged[:k]


def create_default_retriever() -> HybridRetriever:
    rag_enabled = os.getenv("RAG_ENABLED", "true").lower() == "true"
    top_k = int(os.getenv("RAG_TOP_K", "4"))
    min_score = float(os.getenv("RAG_MIN_SCORE", "0.15"))
    return HybridRetriever(enabled=rag_enabled, top_k=top_k, min_score=min_score)
