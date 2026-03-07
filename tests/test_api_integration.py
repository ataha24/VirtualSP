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
    """Verify full session flow: start -> turn -> state -> end"""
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
    session_id = session_data["session_id"]
    assert session_id is not None

    # 3. Send a turn
    # We use a mocked engine ideally, but for integration we rely on the logic 
    # to handle missing LLM clients gracefully (heuristic fallback)
    turn_resp = client.post("/api/session/turn", json={
        "session_id": session_id,
        "trainee_utterance": "Hello, how are you feeling today?"
    })
    assert turn_resp.status_code == 200, turn_resp.text
    turn_data = turn_resp.json()
    assert "patient_response" in turn_data
    assert turn_data["turn_number"] == 1

    # 4. Check state
    state_resp = client.get(f"/api/session/{session_id}/state")
    assert state_resp.status_code == 200
    state_data = state_resp.json()
    assert state_data["session_id"] == session_id
    assert state_data["turn_count"] == 1

    # 5. End session
    del_resp = client.delete(f"/api/session/{session_id}")
    assert del_resp.status_code == 200

    # 6. Verify session is gone
    check_resp = client.get(f"/api/session/{session_id}/state")
    assert check_resp.status_code == 404
