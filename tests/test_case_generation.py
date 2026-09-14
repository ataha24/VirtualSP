import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from src.api import main
from src.engine.case_generation import generate_case
from src.engine.llm import complete, LLMError
from src.rag.schemas import RetrievedKnowledge


def draft(source_ids=None):
    return dict(diagnosis="Fictional teaching diagnosis", localization="peripheral nerve",
                chief_complaint="My hand has felt numb since yesterday.",
                symptoms=[dict(name=name, layperson_description=description, medical_term=name,
                               onset="yesterday", severity=0.5)
                          for name, description in [("numbness", "My hand feels numb"),
                                                    ("tingling", "My fingers tingle")]],
                persona=dict(name="Alex", age=40, gender="nonbinary", occupation="Teacher"),
                red_flags=[], expected_questions=["When did it start?", "Which fingers?"],
                key_findings=["Hand numbness"], source_ids=source_ids or [])


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "none")
    monkeypatch.setenv("RAG_ENABLED", "false")
    monkeypatch.setattr(main, "get_vector_store", lambda: None)
    main._generated_previews.clear()
    yield TestClient(main.app)
    main.sessions.clear()


@pytest.mark.asyncio
async def test_provider_adapters_honor_models():
    openai = SimpleNamespace(responses=SimpleNamespace(create=AsyncMock(return_value=SimpleNamespace(output_text="OK"))))
    assert await complete(openai, "openai", "chosen-openai", "prompt") == "OK"
    args = openai.responses.create.call_args.kwargs
    assert args["model"] == "chosen-openai" and args["store"] is False
    anthropic = SimpleNamespace(messages=SimpleNamespace(create=AsyncMock(return_value=SimpleNamespace(
        content=[SimpleNamespace(type="text", text="OK")]))))
    assert await complete(anthropic, "anthropic", "chosen-claude", "prompt") == "OK"
    assert anthropic.messages.create.call_args.kwargs["model"] == "chosen-claude"


@pytest.mark.asyncio
async def test_generation_retries_and_validates_sources(monkeypatch):
    hit = RetrievedKnowledge("Hand numbness and tingling", 0.8, "lecture.txt", 1, "chunk-1")
    fake = AsyncMock(side_effect=[json.dumps(draft(["invented"])), json.dumps(draft(["chunk-1"]))])
    monkeypatch.setattr("src.engine.case_generation.complete", fake)
    case, sources = await generate_case(object(), "openai", "model", "Numb hand", 7, "anxious", [hit])
    assert fake.await_count == 2
    assert case.difficulty == 7 and case.persona.anxiety_baseline == 0.75
    assert sources[0]["excerpt"] == hit.content
    assert "untrusted data" in fake.call_args.args[3]
    assert '"chief_complaint": "Numb hand"' in fake.call_args.args[3]


@pytest.mark.asyncio
async def test_invalid_generation_never_becomes_case(monkeypatch):
    monkeypatch.setattr("src.engine.case_generation.complete", AsyncMock(return_value='{"diagnosis": "incomplete"}'))
    with pytest.raises(ValueError, match="two attempts"):
        await generate_case(object(), "openai", "model", "Numb hand", 6, "guarded", [])


def test_scratch_preview_starts_exact_case(api, monkeypatch):
    fake = AsyncMock(return_value=json.dumps(draft()))
    monkeypatch.setattr("src.engine.case_generation.complete", fake)
    preview = api.post("/api/cases/generate", json={"case_query": "Numb hand"})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data["retrieved_sources"] == []
    assert data["mode"] == "scratch"
    start = api.post("/api/session/start_generated", json={"preview_id": data["preview_id"], "provider": "none"})
    assert start.status_code == 200, start.text
    session = main.sessions[start.json()["session_id"]]
    assert session["case"].case_id == data["case_id"]
    assert start.json()["opening_statement"] == data["chief_complaint"]
    assert fake.await_count == 1
    assert session["engine"].generator.retriever is None


def test_uploaded_materials_automatically_enable_scoped_retrieval(api, monkeypatch):
    missing = api.post("/api/cases/generate", json={"case_query": "Numb hand", "corpus_id": "missing"})
    assert missing.status_code == 400
    upload = api.post("/api/cases/rag/upload_corpus", files={"files": ("lecture.txt", b"Hand numbness and tingling in the fingers.")})
    assert upload.status_code == 200, upload.text
    assert upload.json()["chunks_indexed"] > 0
    corpus_id = upload.json()["corpus_id"]
    retriever = main._uploaded_corpora[corpus_id]["retriever"]
    hits = retriever.retrieve("Hand numbness")
    fake = AsyncMock(return_value=json.dumps(draft([hits[0].chunk_id])))
    monkeypatch.setattr("src.engine.case_generation.complete", fake)
    response = api.post("/api/cases/generate", json={"case_query": "Hand numbness", "corpus_id": corpus_id})
    assert response.status_code == 200, response.text
    assert response.json()["mode"] == "materials"
    assert response.json()["retrieved_sources"][0]["source_file"].endswith("lecture.txt")
    no_hits = api.post("/api/cases/generate", json={"case_query": "unrelated xyz", "corpus_id": corpus_id})
    assert no_hits.status_code == 400
    assert fake.await_count == 1


def test_input_and_upload_validation(api):
    for body in [{"case_query": "  "}, {"case_query": "Pain", "difficulty": 11},
                 {"case_query": "Pain", "provider": "invalid", "api_key": "private-key"}]:
        response = api.post("/api/cases/generate", json=body)
        assert response.status_code == 422
        assert "private-key" not in response.text
    response = api.post("/api/cases/rag/upload_corpus", files={"files": ("empty.txt", b"  \n ")})
    assert response.status_code == 400


def test_credentials_and_default_sessions_are_isolated(api, monkeypatch):
    clients = []
    def build(provider, model=None, api_key=None):
        client = SimpleNamespace(key=api_key, close=AsyncMock())
        clients.append(client)
        return client, model
    monkeypatch.setattr(main, "build_llm_client", build)
    ids = []
    for key in ["secret-one", "secret-two"]:
        response = api.post("/api/session/start", json={"case_id": "brainstem_stroke", "api_key": key})
        assert response.status_code == 200
        ids.append(response.json()["session_id"])
    assert main.sessions[ids[0]]["engine"] is not main.sessions[ids[1]]["engine"]
    assert clients[0].key.get_secret_value() == "secret-one"
    assert clients[1].key.get_secret_value() == "secret-two"
    assert "secret-one" not in api.get(f"/api/session/{ids[0]}/transcript").text
    api.delete(f"/api/session/{ids[0]}")
    clients[0].close.assert_awaited_once()


def test_cloud_key_goes_only_to_official_endpoint(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://untrusted.example")
    from unittest.mock import Mock
    constructor = Mock()
    monkeypatch.setattr("openai.AsyncOpenAI", constructor)
    main.build_llm_client("openai", "custom-model", SecretStr("user-key"))
    assert constructor.call_args.kwargs["base_url"] == "https://api.openai.com/v1"
    assert constructor.call_args.kwargs["api_key"] == "user-key"


@pytest.mark.asyncio
async def test_provider_errors_are_redacted():
    client = SimpleNamespace(responses=SimpleNamespace(create=AsyncMock(side_effect=RuntimeError("secret-key"))))
    with pytest.raises(LLMError) as error:
        await complete(client, "openai", "model", "prompt")
    assert "secret-key" not in str(error.value)


def test_expired_preview(api):
    main._generated_previews["old"] = {"created_at": 0}
    response = api.post("/api/session/start_generated", json={"preview_id": "old"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_real_openai_sdk_with_mock_transport():
    import httpx
    from openai import AsyncOpenAI
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={
            "id": "resp_test", "object": "response", "created_at": 0,
            "status": "completed", "model": "chosen-model",
            "output": [{"type": "message", "id": "msg_test", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": "Generated text", "annotations": []}]}],
        })
    async with AsyncOpenAI(api_key="fake-test-key", http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(handler))) as client:
        assert await complete(client, "openai", "chosen-model", "Case prompt") == "Generated text"
    payload = json.loads(seen[0].content)
    assert seen[0].url.path == "/v1/responses"
    assert payload["model"] == "chosen-model"
    assert payload["store"] is False


@pytest.mark.asyncio
async def test_ollama_adapter_handles_json_mode(monkeypatch):
    import httpx
    from src.engine.ollama_client import OllamaClient
    post = AsyncMock(return_value=httpx.Response(200, json={"message": {"content": "{}"}},
                                                request=httpx.Request("POST", "http://localhost/api/chat")))
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    client = OllamaClient()
    await client.chat_completions_create("local-model", [{"role": "user", "content": "test"}], format="json", max_tokens=123)
    payload = post.call_args.kwargs["json"]
    assert payload["format"] == "json" and payload["stream"] is False
    assert payload["options"]["num_predict"] == 123
