import json
from pathlib import Path

from src.rag.retriever import HybridRetriever


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def test_keyword_fallback_retrieval_and_contract(tmp_path):
    base_dir = tmp_path / "knowledge"
    chunks_path = base_dir / "index" / "chunks.jsonl"
    _write_jsonl(
        chunks_path,
        [
            {
                "chunk_id": "c1",
                "source_file": "lecture.pdf",
                "page": 3,
                "content_type": "lecture",
                "topics": ["brainstem", "stroke"],
                "difficulty_tag": "advanced",
                "text": "Brainstem stroke can produce crossed sensory findings and dysphagia.",
            },
            {
                "chunk_id": "c2",
                "source_file": "journal.pdf",
                "page": 8,
                "content_type": "journal",
                "topics": ["motor_systems"],
                "difficulty_tag": "intermediate",
                "text": "Corticospinal tract lesions produce contralateral weakness.",
            },
        ],
    )
    retriever = HybridRetriever(base_dir=str(base_dir), enabled=True, top_k=4, min_score=0.0)
    hits = retriever.retrieve("crossed findings in brainstem stroke", context_filters={"intent": "general"})

    assert len(hits) >= 1
    top = hits[0]
    assert top.chunk_id == "c1"
    assert isinstance(top.score, float)
    assert top.source_file
    assert top.page > 0
    assert isinstance(top.topics, list)


def test_filters_respect_difficulty_and_intent(tmp_path):
    base_dir = tmp_path / "knowledge"
    chunks_path = base_dir / "index" / "chunks.jsonl"
    _write_jsonl(
        chunks_path,
        [
            {
                "chunk_id": "basic",
                "source_file": "a.pdf",
                "page": 1,
                "content_type": "lecture",
                "topics": ["stroke"],
                "difficulty_tag": "basic",
                "text": "Stroke overview and definitions.",
            },
            {
                "chunk_id": "timeline",
                "source_file": "b.pdf",
                "page": 2,
                "content_type": "lecture",
                "topics": ["stroke"],
                "difficulty_tag": "advanced",
                "text": "Sudden onset versus gradual progression helps timeline localization.",
            },
        ],
    )
    retriever = HybridRetriever(base_dir=str(base_dir), enabled=True, top_k=4, min_score=0.0)

    hits = retriever.retrieve(
        "onset timeline stroke",
        context_filters={"difficulty": 8, "intent": "timeline", "diagnosis_family": "stroke"},
    )
    assert len(hits) == 1
    assert hits[0].chunk_id == "timeline"

