import pytest
from fastapi.testclient import TestClient

import api
from linkedin_ai_agent.graph import nodes
from linkedin_ai_agent.graph.edges import route_critic, route_mode


def test_document_mode_has_its_own_route():
    assert route_mode({"mode": "document"}) == "document"


def test_document_mode_needs_revision_goes_to_human_review():
    state = {
        "mode": "document",
        "workflow_status": "pending_review",
        "critique": {"decision": "needs_revision"},
        "revision_count": 0,
    }

    assert route_critic(state) == "manual_review"


def test_document_mode_approved_critique_goes_to_approval():
    state = {
        "mode": "document",
        "workflow_status": "pending_review",
        "critique": {"decision": "approved"},
        "revision_count": 0,
    }

    assert route_critic(state) == "approved"


def test_input_node_accepts_document_mode_with_a_document_id():
    result = nodes.input_node({
        "mode": "document",
        "user_input": "Write a post about the key ideas",
        "document_id": "doc-1",
    })

    assert result["mode"] == "document"


def test_input_node_requires_document_id_in_document_mode():
    with pytest.raises(ValueError, match="document_id"):
        nodes.input_node({
            "mode": "document",
            "user_input": "Write a post about the key ideas",
        })


def test_research_node_in_document_mode_uses_the_document_pipeline(monkeypatch):
    monkeypatch.setattr(
        nodes,
        "gather_document_research",
        lambda document_id, query: {
            "research_results": [{"source_id": "D1"}],
            "retrieval_outcome": "correct",
            "retrieval_grades": [],
        }
    )
    monkeypatch.setattr(
        nodes,
        "search_web",
        lambda query: pytest.fail("Document mode should not call web search directly.")
    )

    result = nodes.research_node({
        "mode": "document",
        "user_input": "Write about the key ideas",
        "document_id": "doc-1",
    })

    assert result["research_results"] == [{"source_id": "D1"}]
    assert result["retrieval_outcome"] == "correct"
    assert result["workflow_status"] == "research_completed"


def test_run_rejects_document_mode_without_document_id():
    client = TestClient(api.app)

    response = client.post(
        "/run",
        json={"mode": "document", "user_input": "Write a post"}
    )

    assert response.status_code == 400


def test_run_rejects_unknown_document(monkeypatch):
    monkeypatch.setattr(api, "get_document", lambda document_id: None)

    client = TestClient(api.app)

    response = client.post(
        "/run",
        json={
            "mode": "document",
            "user_input": "Write a post",
            "document_id": "does-not-exist",
        }
    )

    assert response.status_code == 400


def test_known_document_is_added_to_the_initial_state(monkeypatch):
    monkeypatch.setattr(
        api,
        "get_document",
        lambda document_id: {"document_id": document_id, "filename": "a.txt", "chunk_count": 2}
    )

    state = api.build_initial_state(
        api.RunRequest(mode="document", user_input="Write a post", document_id="abc")
    )

    assert state == {
        "mode": "document",
        "user_input": "Write a post",
        "document_id": "abc",
    }