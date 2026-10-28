from types import SimpleNamespace

import pytest

from src.engine.generator import ResponseGenerator


@pytest.mark.asyncio
async def test_retrieved_sources_keep_provenance_and_readable_excerpts(monkeypatch):
    url = "https://example.org/clinical-reference"
    content = ("Clinical reference text. " * 30).strip()

    class Retriever:
        def query_clinical(self, query, top_k):
            assert query == "Stroke When did it start?"
            assert top_k == 3
            return [{
                "source": "Clinical reference",
                "source_url": url,
                "content": content,
                "relevance": 0.12345,
            }]

    generator = ResponseGenerator(retriever=Retriever())
    monkeypatch.setattr(generator, "_build_system_prompt", lambda **kwargs: "")
    monkeypatch.setattr(generator, "_build_messages", lambda *args: [])
    monkeypatch.setattr(generator, "_generate_fallback", lambda *args, **kwargs: "This morning.")

    _, sources = await generator.generate(
        state=SimpleNamespace(clinical=SimpleNamespace(diagnosis="Stroke")),
        trainee_utterance="When did it start?",
        classification=None,
        newly_disclosed=[],
        emotional_event=None,
        case=None,
    )

    assert sources[0]["source_url"] == url
    assert sources[0]["source"] == "Clinical reference"
    assert sources[0]["relevance"] == 0.123
    excerpt = sources[0]["content"]
    assert len(excerpt) <= 400
    assert excerpt.endswith("…")
    assert content.startswith(excerpt[:-1])
    # Truncation stops at a word boundary.
    assert content[len(excerpt) - 1].isspace()
