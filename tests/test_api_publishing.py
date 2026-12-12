
import asyncio
import api
import pytest
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool


class FakeGraph:

    def __init__(self, result):
        self.result = result

    def invoke(self, command, config):
        return self.result


def run_decision(monkeypatch, result, claim_allowed=True, token_expiry=None):
    from datetime import datetime, timedelta, timezone

    api.app.state.graph = FakeGraph(result)

    published_posts = []

    async def fake_publish(text):
        published_posts.append(text)

        return {
            "published": True,
            "post_id": "mock-post-123"
        }

    monkeypatch.setattr(
        api,
        "publish_to_linkedin",
        fake_publish
    )
        # Mock LinkedIn credentials
    monkeypatch.setattr(
        api.app.state,
        "linkedin_access_token",
        "fake-test-token",
        raising=False
    )

    monkeypatch.setattr(
        api.app.state,
        "linkedin_member_id",
        "fake-member-id",
        raising=False
    )

    # Mock publishing database operations
    monkeypatch.setattr(
        api,
        "claim_publish_attempt",
        lambda thread_id: claim_allowed
)

    monkeypatch.setattr(
        api,
        "mark_published",
        lambda thread_id, post_id: None
    )

    monkeypatch.setattr(
        api,
        "mark_uncertain",
        lambda thread_id: None
    )
    request = api.DecisionRequest(
        thread_id="test-thread",
        decision="approve",
        feedback=""
    )
    if token_expiry is None:
        token_expiry = datetime.now(timezone.utc) + timedelta(hours=1)

    monkeypatch.setattr(
        api.app.state,
        "linkedin_token_expires_at",
        token_expiry,
        raising=False
    )

    response = asyncio.run(
        api.make_decision(request)
    )



    return response, published_posts


def test_approved_post_triggers_publishing(monkeypatch):

    result = {
        "generated_post": "Test LinkedIn post",
        "approval_status": "approve",
        "terminal_outcome": "approved",
        "workflow_status": "approved"
    }

    response, published_posts = run_decision(
        monkeypatch,
        result
    )

    assert len(published_posts) == 1
    assert published_posts[0] == "Test LinkedIn post"
    assert response["status"] == "published"
    assert response["linkedin"]["published"] is True


def test_revised_post_does_not_publish(monkeypatch):

    result = {
        "generated_post": "Revised LinkedIn post",
        "approval_status": "revise",
        "terminal_outcome": "",
        "workflow_status": "pending_review"
    }

    response, published_posts = run_decision(
        monkeypatch,
        result
    )

    assert published_posts == []
    assert response["status"] == "pending_review"


def test_rejected_post_does_not_publish(monkeypatch):

    result = {
        "generated_post": "Rejected LinkedIn post",
        "approval_status": "reject",
        "terminal_outcome": "rejected",
        "workflow_status": "rejected"
    }

    response, published_posts = run_decision(
        monkeypatch,
        result
    )

    assert published_posts == []
    assert response["status"] == "rejected"


def test_duplicate_approval_does_not_publish(monkeypatch):

    result = {
        "generated_post": "Test LinkedIn post",
        "approval_status": "approve",
        "terminal_outcome": "approved",
        "workflow_status": "approved"
    }

    with pytest.raises(HTTPException) as error:
        run_decision(
            monkeypatch,
            result,
            claim_allowed=False
        )

    assert error.value.status_code == 409



def test_expired_token_does_not_publish(monkeypatch):

    from datetime import datetime, timedelta, timezone

    result = {
        "generated_post": "Test LinkedIn post",
        "approval_status": "approve",
        "terminal_outcome": "approved",
        "workflow_status": "approved"
    }

    claim_calls = []

    monkeypatch.setattr(
        api,
        "claim_publish_attempt",
        lambda thread_id: claim_calls.append(thread_id) or True
    )

    expired_time = datetime.now(timezone.utc) - timedelta(hours=1)

    with pytest.raises(HTTPException) as error:
        run_decision(
            monkeypatch,
            result,
            token_expiry=expired_time
        )

    assert error.value.status_code == 401
    assert claim_calls == []




def test_no_public_publish_route():
    paths = {route.path for route in api.app.routes}
    assert "/linkedin/publish" not in paths


def test_decision_runs_graph_off_event_loop(monkeypatch):
    import threading

    seen = {}
    original_invoke = FakeGraph.invoke

    def recording_invoke(self, command, config):
        seen["thread"] = threading.get_ident()
        return original_invoke(self, command, config)

    monkeypatch.setattr(FakeGraph, "invoke", recording_invoke)

    result = {
        "generated_post": "Revised LinkedIn post",
        "approval_status": "revise",
        "terminal_outcome": "",
        "workflow_status": "pending_review"
    }

    run_decision(monkeypatch, result)

    assert seen["thread"] != threading.get_ident()


def run_failed_publish(monkeypatch, publish_error):
    from datetime import datetime, timedelta, timezone

    api.app.state.graph = FakeGraph({
        "generated_post": "Test LinkedIn post",
        "approval_status": "approve",
        "terminal_outcome": "approved",
        "workflow_status": "approved"
    })

    marks = []

    async def failing_publish(text):
        raise publish_error

    monkeypatch.setattr(api, "publish_to_linkedin", failing_publish)
    monkeypatch.setattr(api.app.state, "linkedin_access_token", "fake-test-token", raising=False)
    monkeypatch.setattr(api.app.state, "linkedin_member_id", "fake-member-id", raising=False)
    monkeypatch.setattr(
        api.app.state,
        "linkedin_token_expires_at",
        datetime.now(timezone.utc) + timedelta(hours=1),
        raising=False
    )
    monkeypatch.setattr(api, "claim_publish_attempt", lambda thread_id: True)
    monkeypatch.setattr(api, "mark_published", lambda thread_id, post_id: marks.append("published"))
    monkeypatch.setattr(api, "mark_uncertain", lambda thread_id: marks.append("uncertain"))
    monkeypatch.setattr(api, "mark_failed", lambda thread_id: marks.append("failed"))

    request = api.DecisionRequest(
        thread_id="test-thread",
        decision="approve",
        feedback=""
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(api.make_decision(request))

    return error.value, marks


def test_linkedin_rejection_marks_publish_as_failed(monkeypatch):
    rejection = api.LinkedInRejectedPost(
        status_code=502,
        detail="LinkedIn refused the post"
    )

    error, marks = run_failed_publish(monkeypatch, rejection)

    assert marks == ["failed"]
    assert error.status_code == 502


def test_unknown_publish_outcome_marks_publish_as_uncertain(monkeypatch):
    unsure = HTTPException(status_code=502, detail="LinkedIn is down")

    error, marks = run_failed_publish(monkeypatch, unsure)

    assert marks == ["uncertain"]


@pytest.mark.parametrize("status_code, rejected", [
    (422, True),
    (429, True),
    (500, False),
])
def test_linkedin_status_codes_are_classified(monkeypatch, status_code, rejected):
    import httpx
    from datetime import datetime, timedelta, timezone

    real_client = httpx.AsyncClient

    def fake_client(*args, **kwargs):
        return real_client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(status_code, text="error")
            )
        )

    monkeypatch.setattr(api.httpx, "AsyncClient", fake_client)
    monkeypatch.setattr(api.app.state, "linkedin_access_token", "fake-test-token", raising=False)
    monkeypatch.setattr(api.app.state, "linkedin_member_id", "fake-member-id", raising=False)
    monkeypatch.setattr(
        api.app.state,
        "linkedin_token_expires_at",
        datetime.now(timezone.utc) + timedelta(hours=1),
        raising=False
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(api.publish_to_linkedin("Test post"))

    assert isinstance(error.value, api.LinkedInRejectedPost) is rejected