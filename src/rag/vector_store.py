"""
Vector Store for RAG

Two backends, selected automatically:

  _ChromaBackend  – ChromaDB with sentence-transformers embeddings (optional,
                    requires chromadb + sentence-transformers; broken on Python 3.14
                    due to chromadb's internal Pydantic v1 dependency).

  _TfidfBackend   – Pure-Python TF-IDF cosine similarity persisted as JSON.
                    No external dependencies; always available; works on Python 3.14+.

VectorStore picks ChromaDB if it loads cleanly, otherwise falls back to TF-IDF.
The public API is identical for both backends.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional


# ── Optional ChromaDB import ──────────────────────────────────────────────────

try:
    import chromadb as _chromadb

    try:
        from chromadb.utils.embedding_functions import (
            SentenceTransformerEmbeddingFunction as _STEF,
        )
        _HAS_STEF = True
    except Exception:
        try:
            from chromadb.utils.embedding_functions.sentence_transformer_embedding_function import (
                SentenceTransformerEmbeddingFunction as _STEF,
            )
            _HAS_STEF = True
        except Exception:
            _HAS_STEF = False

    _HAS_CHROMA = True
except Exception:
    _HAS_CHROMA = False
    _HAS_STEF = False


# ── TF-IDF helpers (pure Python) ──────────────────────────────────────────────

def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z]{2,}", text.lower())


def _tfidf_scores(query: str, documents: List[str]) -> List[float]:
    """Return cosine-similarity scores between query and each document."""
    q_tokens = _tokenize(query)
    d_tokens = [_tokenize(d) for d in documents]

    if not q_tokens or not documents:
        return [0.0] * len(documents)

    # Vocabulary
    vocab: List[str] = list({t for t in q_tokens} | {t for dt in d_tokens for t in dt})
    v_idx = {t: i for i, t in enumerate(vocab)}
    N = len(documents)

    # IDF (smoothed)
    df = [sum(1 for dt in d_tokens if t in set(dt)) for t in vocab]
    idf = [math.log((N + 1) / (d + 1)) + 1.0 for d in df]

    def _vec(tokens: List[str]) -> List[float]:
        count = Counter(tokens)
        total = len(tokens) or 1
        v = [0.0] * len(vocab)
        for t, c in count.items():
            if t in v_idx:
                v[v_idx[t]] = (c / total) * idf[v_idx[t]]
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    q_vec = _vec(q_tokens)
    scores = []
    for dt in d_tokens:
        d_vec = _vec(dt)
        scores.append(sum(q_vec[i] * d_vec[i] for i in range(len(vocab))))
    return scores


# ── Backends ──────────────────────────────────────────────────────────────────

class _TfidfBackend:
    """
    JSON-persisted TF-IDF store.  No external deps; works on Python 3.14+.
    """

    def __init__(self, persist_dir: str) -> None:
        self._path = Path(persist_dir) / "tfidf_store.json"
        self._data: Dict[str, List[Dict]] = {"clinical": [], "ethics": []}

    def initialize(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if self._path.exists():
            try:
                with open(self._path) as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {"clinical": [], "ethics": []}
        print("[RAG] Using pure-Python TF-IDF backend (chromadb unavailable on Python 3.14+).")

    def _save(self) -> None:
        with open(self._path, "w") as f:
            json.dump(self._data, f)

    def add_chunks(self, chunks) -> int:
        added = 0
        existing_ids: Dict[str, set] = {
            col: {item["id"] for item in items}
            for col, items in self._data.items()
        }
        for chunk in chunks:
            col = chunk.category if chunk.category in self._data else "clinical"
            doc_id = f"{abs(hash(chunk.source_url))}_{chunk.chunk_index}"
            if doc_id not in existing_ids.get(col, set()):
                self._data.setdefault(col, []).append({
                    "id": doc_id,
                    "text": chunk.text,
                    "source": (chunk.metadata or {}).get("source_name", ""),
                    "source_url": chunk.source_url,
                })
                added += 1
        if added:
            self._save()
        return added

    def query(self, query: str, collection: str, top_k: int) -> List[Dict[str, Any]]:
        items = self._data.get(collection, [])
        if not items:
            return []
        texts = [item["text"] for item in items]
        scores = _tfidf_scores(query, texts)
        ranked = sorted(zip(scores, items), key=lambda x: x[0], reverse=True)
        return [
            {
                "content": item["text"],
                "relevance": round(score, 4),
                "source": item.get("source", ""),
                "source_url": item.get("source_url", ""),
            }
            for score, item in ranked[:top_k]
            if score > 0
        ]

    def count(self, collection: str) -> int:
        return len(self._data.get(collection, []))


class _ChromaBackend:
    """
    ChromaDB backend with optional sentence-transformer embeddings.
    Raises on __init__ if chromadb cannot be imported.
    """

    EMBED_MODEL = "all-MiniLM-L6-v2"

    def __init__(self, persist_dir: str) -> None:
        if not _HAS_CHROMA:
            raise ImportError("chromadb not available")
        self._persist_dir = persist_dir
        self._client = None
        self._clinical = None
        self._ethics = None

    def initialize(self) -> None:
        import os
        os.environ.pop("CHROMA_SERVER_NOFILE", None)
        Path(self._persist_dir).mkdir(parents=True, exist_ok=True)
        self._client = _chromadb.PersistentClient(path=self._persist_dir)
        ef = self._embedding_fn()
        kw: Dict[str, Any] = {"metadata": {"hnsw:space": "cosine"}}
        if ef:
            kw["embedding_function"] = ef
        self._clinical = self._client.get_or_create_collection(name="clinical_cases", **kw)
        self._ethics = self._client.get_or_create_collection(name="ethics_guidelines", **kw)

    def _embedding_fn(self):
        if not _HAS_STEF:
            return None
        try:
            return _STEF(model_name=self.EMBED_MODEL)
        except Exception:
            return None

    def _collection(self, name: str):
        return self._clinical if name == "clinical" else self._ethics

    def add_chunks(self, chunks) -> int:
        docs_c, ids_c, metas_c = [], [], []
        docs_e, ids_e, metas_e = [], [], []
        for chunk in chunks:
            doc_id = f"{abs(hash(chunk.source_url))}_{chunk.chunk_index}"
            meta = {
                "source_url": chunk.source_url,
                "source_name": (chunk.metadata or {}).get("source_name", ""),
                "chunk_index": chunk.chunk_index,
            }
            if chunk.category == "ethics":
                docs_e.append(chunk.text); ids_e.append(doc_id); metas_e.append(meta)
            else:
                docs_c.append(chunk.text); ids_c.append(doc_id); metas_c.append(meta)
        added = 0
        if docs_c:
            self._clinical.upsert(documents=docs_c, ids=ids_c, metadatas=metas_c)
            added += len(docs_c)
        if docs_e:
            self._ethics.upsert(documents=docs_e, ids=ids_e, metadatas=metas_e)
            added += len(docs_e)
        return added

    def query(self, query: str, collection: str, top_k: int) -> List[Dict[str, Any]]:
        col = self._collection(collection)
        n = min(top_k, col.count())
        if n == 0:
            return []
        results = col.query(query_texts=[query], n_results=n)
        docs = (results.get("documents") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        return [
            {
                "content": doc,
                "relevance": round(1.0 - float(distances[i]), 4),
                "source": (metas[i] if i < len(metas) else {}).get("source_name", ""),
                "source_url": (metas[i] if i < len(metas) else {}).get("source_url", ""),
            }
            for i, doc in enumerate(docs)
        ]

    def count(self, collection: str) -> int:
        col = self._collection(collection)
        return col.count() if col else 0


# ── Public facade ─────────────────────────────────────────────────────────────

class VectorStore:
    """
    Public vector store.  Tries ChromaDB first; falls back to TF-IDF on failure
    (e.g. Python 3.14 where chromadb's Pydantic v1 dependency is broken).
    """

    DEFAULT_PERSIST_DIR = str(
        Path(__file__).parent.parent.parent / "data" / "rag_db"
    )

    def __init__(self, persist_dir: Optional[str] = None) -> None:
        self.persist_dir = persist_dir or self.DEFAULT_PERSIST_DIR
        self._backend = None
        self._initialized = False

    def initialize(self) -> None:
        """Select and initialise the best available backend."""
        # Try ChromaDB first
        try:
            backend = _ChromaBackend(self.persist_dir)
            backend.initialize()
            self._backend = backend
            print("[RAG] Using ChromaDB backend.")
        except Exception as e:
            print(f"[RAG] ChromaDB unavailable ({e}); falling back to TF-IDF backend.")
            backend = _TfidfBackend(self.persist_dir)
            backend.initialize()
            self._backend = backend
        self._initialized = True

    def add_chunks(self, chunks) -> int:
        if not self._initialized or self._backend is None:
            return 0
        return self._backend.add_chunks(chunks)

    def query_clinical(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self._initialized or self._backend is None:
            return []
        try:
            return self._backend.query(query, "clinical", top_k)
        except Exception as e:
            print(f"[RAG] Clinical query error: {e}")
            return []

    def query_ethics(self, query: str, top_k: int = 2) -> List[Dict[str, Any]]:
        if not self._initialized or self._backend is None:
            return []
        try:
            return self._backend.query(query, "ethics", top_k)
        except Exception as e:
            print(f"[RAG] Ethics query error: {e}")
            return []

    def get_collection_counts(self) -> Dict[str, int]:
        if not self._initialized or self._backend is None:
            return {"clinical": 0, "ethics": 0}
        return {
            "clinical": self._backend.count("clinical"),
            "ethics": self._backend.count("ethics"),
        }

    def is_populated(self) -> bool:
        return sum(self.get_collection_counts().values()) > 0
