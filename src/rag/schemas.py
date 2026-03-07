"""
Typed contracts for RAG knowledge chunks and retrieval results.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class KnowledgeChunk:
    chunk_id: str
    source_file: str
    page: int
    content_type: str
    topics: List[str]
    difficulty_tag: str
    text: str


@dataclass
class RetrievedKnowledge:
    content: str
    score: float
    source_file: str
    page: int
    chunk_id: str
    topics: List[str] = field(default_factory=list)
