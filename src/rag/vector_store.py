"""
Vector Store for RAG

Wraps ChromaDB with two persistent collections:
  - clinical_cases    : neurology case reports and presentations
  - ethics_guidelines : medical ethics guidance

Embeddings are produced by sentence-transformers (all-MiniLM-L6-v2).
Falls back gracefully if chromadb / sentence-transformers are not installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False


class VectorStore:
    """
    Persistent ChromaDB-backed store with two collections.

    Usage::

        store = VectorStore()
        store.initialize()
        store.add_chunks(chunks)          # list[DocumentChunk]
        results = store.query_clinical("stroke weakness arm", top_k=3)
    """

    DEFAULT_PERSIST_DIR = str(
        Path(__file__).parent.parent.parent / "data" / "rag_db"
    )
    EMBED_MODEL = "all-MiniLM-L6-v2"

    def __init__(self, persist_dir: Optional[str] = None) -> None:
        self.persist_dir = persist_dir or self.DEFAULT_PERSIST_DIR
        self._client = None
        self._clinical: Any = None
        self._ethics: Any = None
        self._initialized = False

        if not HAS_CHROMA:
            print("[RAG] Warning: chromadb not installed — vector search disabled.")

    # ── Initialisation ─────────────────────────────────────────────────────

    def initialize(self) -> None:
        """Create (or reopen) the persistent collections."""
        if not HAS_CHROMA:
            return
        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=self.persist_dir)
        ef = self._embedding_function()
        kwargs_base: Dict[str, Any] = {"metadata": {"hnsw:space": "cosine"}}
        if ef:
            kwargs_base["embedding_function"] = ef
        self._clinical = self._client.get_or_create_collection(
            name="clinical_cases", **kwargs_base
        )
        self._ethics = self._client.get_or_create_collection(
            name="ethics_guidelines", **kwargs_base
        )
        self._initialized = True

    def _embedding_function(self):
        try:
            return SentenceTransformerEmbeddingFunction(
                model_name=self.EMBED_MODEL
            )
        except Exception as e:
            print(f"[RAG] Embedding function unavailable ({e}); using ChromaDB default.")
            return None

    # ── Write ──────────────────────────────────────────────────────────────

    def add_chunks(self, chunks) -> int:
        """Upsert DocumentChunk objects into the appropriate collection."""
        if not HAS_CHROMA or not self._initialized:
            return 0

        clinical_docs, clinical_ids, clinical_metas = [], [], []
        ethics_docs, ethics_ids, ethics_metas = [], [], []

        for chunk in chunks:
            # Stable ID: hash of URL + index
            doc_id = f"{abs(hash(chunk.source_url))}_{chunk.chunk_index}"
            meta = {
                "source_url": chunk.source_url,
                "source_name": (chunk.metadata or {}).get("source_name", ""),
                "chunk_index": chunk.chunk_index,
            }
            if chunk.category == "ethics":
                ethics_docs.append(chunk.text)
                ethics_ids.append(doc_id)
                ethics_metas.append(meta)
            else:
                clinical_docs.append(chunk.text)
                clinical_ids.append(doc_id)
                clinical_metas.append(meta)

        added = 0
        if clinical_docs:
            self._clinical.upsert(
                documents=clinical_docs,
                ids=clinical_ids,
                metadatas=clinical_metas,
            )
            added += len(clinical_docs)
        if ethics_docs:
            self._ethics.upsert(
                documents=ethics_docs,
                ids=ethics_ids,
                metadatas=ethics_metas,
            )
            added += len(ethics_docs)
        return added

    # ── Query ──────────────────────────────────────────────────────────────

    def query_clinical(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Semantic search over clinical case content."""
        return self._query(self._clinical, query, top_k)

    def query_ethics(self, query: str, top_k: int = 2) -> List[Dict[str, Any]]:
        """Semantic search over ethics guidelines."""
        return self._query(self._ethics, query, top_k)

    def _query(self, collection, query: str, top_k: int) -> List[Dict[str, Any]]:
        if not HAS_CHROMA or not self._initialized or collection is None:
            return []
        try:
            n = min(top_k, collection.count())
            if n == 0:
                return []
            results = collection.query(query_texts=[query], n_results=n)
            return self._format(results)
        except Exception as e:
            print(f"[RAG] Query error: {e}")
            return []

    @staticmethod
    def _format(results: Dict) -> List[Dict[str, Any]]:
        docs = (results.get("documents") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        formatted = []
        for i, doc in enumerate(docs):
            distance = distances[i] if i < len(distances) else 1.0
            meta = metas[i] if i < len(metas) else {}
            formatted.append(
                {
                    "content": doc,
                    "relevance": round(1.0 - float(distance), 4),
                    "source": meta.get("source_name", ""),
                    "source_url": meta.get("source_url", ""),
                }
            )
        return formatted

    # ── Status ─────────────────────────────────────────────────────────────

    def get_collection_counts(self) -> Dict[str, int]:
        if not HAS_CHROMA or not self._initialized:
            return {"clinical": 0, "ethics": 0}
        return {
            "clinical": self._clinical.count() if self._clinical else 0,
            "ethics": self._ethics.count() if self._ethics else 0,
        }

    def is_populated(self) -> bool:
        return sum(self.get_collection_counts().values()) > 0
