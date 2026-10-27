from fastapi.testclient import TestClient
from src.api.main import app
import pytest

client = TestClient(app)

def test_root():
    """Verify that root endpoint serves the index.html"""
    response = client.get("/")
    assert response.status_code == 200
    # content-type might vary depending on OS implementation of mimetypes, but usually text/html
    assert "text/html" in response.headers["content-type"]

def test_how_it_works_page():
    """The walkthrough page is served at a clean URL"""
    response = client.get("/how-it-works")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

def test_list_cases():
    """Verify that cases can be listed"""
    response = client.get("/api/cases")
    assert response.status_code == 200
    data = response.json()
    assert "cases" in data
    assert isinstance(data["cases"], list)
    # We expect at least the cases we saw in the pull (friedrich_ataxia, multiple_sclerosis, etc)
    assert len(data["cases"]) > 0

def test_session_lifecycle():
    """Verify full stateless session flow: start -> turn -> state -> transcript"""
    # 1. List cases to get a valid ID
    cases_resp = client.get("/api/cases")
    case_id = cases_resp.json()["cases"][0]["case_id"]

    # 2. Start session
    start_resp = client.post("/api/session/start", json={
        "case_id": case_id,
        "trainee_id": "test_auto"
    })
    assert start_resp.status_code == 200
    session_data = start_resp.json()
    token = session_data["session"]
    assert token
    assert session_data["session_id"]

    # 3. Send a turn
    # We use a mocked engine ideally, but for integration we rely on the logic
    # to handle missing LLM clients gracefully (heuristic fallback)
    turn_resp = client.post("/api/session/turn", json={
        "session": token,
        "trainee_utterance": "Hello, how are you feeling today?"
    })
    assert turn_resp.status_code == 200
    turn_data = turn_resp.json()
    assert "patient_response" in turn_data
    assert turn_data["turn_number"] == 1
    assert "debug" in turn_data

    # The refreshed token carries the advanced state forward
    token = turn_data["session"]
    assert token

    # 4. Check state
    state_resp = client.post("/api/session/state", json={"session": token})
    assert state_resp.status_code == 200
    state_data = state_resp.json()
    assert state_data["session_id"] == session_data["session_id"]
    assert state_data["turn_count"] == 1

    # 5. A second turn continues from turn 1 rather than restarting
    turn2 = client.post("/api/session/turn", json={
        "session": token,
        "trainee_utterance": "Can you tell me more about that?"
    })
    assert turn2.status_code == 200
    assert turn2.json()["turn_number"] == 2

    # 6. Transcript reflects both turns
    transcript = client.post("/api/session/transcript", json={"session": turn2.json()["session"]})
    assert transcript.status_code == 200
    body = transcript.json()
    assert body["case_id"]
    assert len([e for e in body["transcript"] if e["role"] == "trainee"]) == 2


def test_session_rejects_tampered_token():
    """A trainee must not be able to edit their own trust score."""
    cases_resp = client.get("/api/cases")
    case_id = cases_resp.json()["cases"][0]["case_id"]

    start = client.post("/api/session/start", json={"case_id": case_id})
    token = start.json()["session"]

    body, signature = token.split(".")
    forged = f"{body}x.{signature}"

    resp = client.post("/api/session/turn", json={
        "session": forged,
        "trainee_utterance": "Hello",
    })
    assert resp.status_code == 401


def test_session_rejects_malformed_token():
    resp = client.post("/api/session/state", json={"session": "not-a-token"})
    assert resp.status_code == 401


def test_session_rejects_unlisted_base_url():
    """A caller cannot point the server at an arbitrary host (SSRF)"""
    case_id = client.get("/api/cases").json()["cases"][0]["case_id"]
    response = client.post(
        "/api/session/start",
        json={"case_id": case_id},
        headers={"X-LLM-Provider": "openai", "X-LLM-Base-Url": "http://169.254.169.254/latest"},
    )
    assert response.status_code == 400

def test_session_rejects_untested_providers():
    """Only Gemini and Groq can be chosen from the browser"""
    case_id = client.get("/api/cases").json()["cases"][0]["case_id"]
    for headers in (
        {"X-LLM-Provider": "anthropic"},
        {"X-LLM-Provider": "openai"},  # plain OpenAI, no allowlisted base URL
        {"X-LLM-Provider": "openai", "X-LLM-Base-Url": "https://openrouter.ai/api/v1"},
    ):
        response = client.post("/api/session/start", json={"case_id": case_id}, headers=headers)
        assert response.status_code == 400, headers

    gemini = {"X-LLM-Provider": "openai", "X-LLM-Base-Url": "https://generativelanguage.googleapis.com/v1beta/openai/"}
    assert client.post("/api/session/start", json={"case_id": case_id}, headers=gemini).status_code == 200

def test_rag_status_endpoint():
    response = client.get("/api/admin/rag/status")
    assert response.status_code == 200
    data = response.json()
    assert "enabled" in data
    assert "chunks_loaded" in data


def test_rag_case_preview_and_session_start():
    preview = client.post(
        "/api/cases/rag/preview",
        json={
            "case_query": "brainstem stroke with vertigo and dysphagia",
            "difficulty": 7,
            "persona_preset": "guarded",
        },
    )
    assert preview.status_code == 200
    preview_data = preview.json()
    assert preview_data["case_id"].startswith("rag_")
    assert len(preview_data["symptoms"]) > 0

    start = client.post(
        "/api/session/start_rag",
        json={
            "case_query": "new case focused on posterior circulation symptoms",
            "difficulty": 6,
            "persona_preset": "anxious",
            "provider": "none",
        },
    )
    assert start.status_code == 200
    start_data = start.json()
    token = start_data["session"]

    turn = client.post(
        "/api/session/turn",
        json={
            "session": token,
            "trainee_utterance": "When did the symptoms start?",
        },
    )
    assert turn.status_code == 200
    assert turn.json()["debug"]["retrieval_used"] in [True, False]

    # A generated case has no file on disk, so it must survive inside the token
    transcript = client.post(
        "/api/session/transcript",
        json={"session": turn.json()["session"]},
    )
    assert transcript.status_code == 200
    assert transcript.json()["case_id"].startswith("rag_")


def test_rag_case_preview_with_user_corpus(tmp_path):
    corpus_file = tmp_path / "custom_corpus.txt"
    corpus_file.write_text(
        "Brainstem stroke can present with vertigo, dysphagia, and crossed sensory findings.",
        encoding="utf-8",
    )

    preview = client.post(
        "/api/cases/rag/preview",
        json={
            "case_query": "brainstem stroke with vertigo and dysphagia",
            "difficulty": 6,
            "persona_preset": "guarded",
            "corpus_file_paths": [str(corpus_file)],
        },
    )
    assert preview.status_code == 200
    payload = preview.json()
    assert len(payload["retrieved_sources"]) > 0
    assert any(source["source_file"] == "custom_corpus.txt" for source in payload["retrieved_sources"])


def test_rag_upload_corpus_and_preview_by_corpus_id():
    upload = client.post(
        "/api/cases/rag/upload_corpus",
        files=[
            (
                "files",
                (
                    "uploaded_brainstem.txt",
                    b"Posterior circulation stroke often causes sudden vertigo and dysphagia.",
                    "text/plain",
                ),
            )
        ],
    )
    assert upload.status_code == 200
    upload_data = upload.json()
    assert "corpus_id" in upload_data
    assert len(upload_data["files"]) == 1

    preview = client.post(
        "/api/cases/rag/preview",
        json={
            "case_query": "brainstem stroke with vertigo and dysphagia",
            "difficulty": 6,
            "persona_preset": "guarded",
            "corpus_id": upload_data["corpus_id"],
        },
    )
    assert preview.status_code == 200
    payload = preview.json()
    assert len(payload["retrieved_sources"]) > 0
    assert any(source["source_file"].endswith("uploaded_brainstem.txt") for source in payload["retrieved_sources"])


def test_rag_upload_corpus_rejects_unsupported_extension():
    upload = client.post(
        "/api/cases/rag/upload_corpus",
        files=[
            ("files", ("payload.exe", b"fake", "application/octet-stream")),
        ],
    )
    assert upload.status_code == 400
    assert "unsupported" in upload.json()["detail"].lower()


def test_rag_preview_rejects_invalid_corpus_id():
    preview = client.post(
        "/api/cases/rag/preview",
        json={
            "case_query": "brainstem stroke with vertigo and dysphagia",
            "difficulty": 6,
            "persona_preset": "guarded",
            "corpus_id": "missing123",
        },
    )
    assert preview.status_code == 400
    assert "invalid or expired corpus_id" in preview.json()["detail"].lower()


def test_rag_case_preview_rejects_missing_corpus_file():
    preview = client.post(
        "/api/cases/rag/preview",
        json={
            "case_query": "brainstem stroke with vertigo and dysphagia",
            "difficulty": 6,
            "persona_preset": "guarded",
            "corpus_file_paths": ["/tmp/virtualsp_this_file_should_not_exist.txt"],
        },
    )
    assert preview.status_code == 400
    assert "not found" in preview.json()["detail"].lower()
