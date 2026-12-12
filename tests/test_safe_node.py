from linkedin_ai_agent.graph.nodes import safe_node
from langgraph.graph import StateGraph, START, END
from typing import TypedDict

class RetryTestState(TypedDict):
    result: str
    retry_count: int
    workflow_status: str
    error_message: str
    failed_node: str
    retryable_error: bool

def test_safe_node_recovers_after_temporary_failure():
    attempts = {"count": 0}

    def unreliable_node(state):
        attempts["count"] += 1

        if attempts["count"] == 1:
            raise Exception("503 Service Unavailable")

        return {"result": "success"}

    wrapped_node = safe_node(unreliable_node, "test_node")

    state = {
        "retry_count": 0,
        "workflow_status": "running",
    }

    # First attempt: simulate a temporary failure
    failed_result = wrapped_node(state)

    assert failed_result["workflow_status"] == "failed"
    assert failed_result["retryable_error"] is True
    assert failed_result["retry_count"] == 1

    # Simulate the state LangGraph would pass to the retry
    retry_state = {**state, **failed_result}

    # Second attempt: the node succeeds
    success_result = wrapped_node(retry_state)

    assert success_result["result"] == "success"
    assert success_result["workflow_status"] == "running"
    assert success_result["error_message"] == ""
    assert success_result["failed_node"] == ""
    assert success_result["retryable_error"] is False
    assert success_result["retry_count"] == 0

    assert attempts["count"] == 2


from linkedin_ai_agent.graph.edges import route_after_node


def test_route_after_node_retries_retryable_error():
    state = {
        "workflow_status": "failed",
        "retryable_error": True,
        "retry_count": 1,
    }

    assert route_after_node(state) == "retry"


def test_route_after_node_stops_after_retry_limit():
    state = {
        "workflow_status": "failed",
        "retryable_error": True,
        "retry_count": 3,
    }

    assert route_after_node(state) == "failed"


def test_route_after_node_does_not_retry_non_retryable_error():
    state = {
        "workflow_status": "failed",
        "retryable_error": False,
        "retry_count": 1,
    }

    assert route_after_node(state) == "failed"


def test_langgraph_retry_loop():
    attempts = {"count": 0}

    def unreliable_node(state):
        attempts["count"] += 1

        if attempts["count"] == 1:
            raise Exception("503 Service Unavailable")

        return {"result": "success"}

    builder = StateGraph(RetryTestState)

    builder.add_node("unreliable", safe_node(unreliable_node, "unreliable"))

    builder.add_edge(START, "unreliable")

    builder.add_conditional_edges(
        "unreliable",
        route_after_node,
        {
            "continue": END,
            "retry": "unreliable",
            "failed": END,
        },
    )

    graph = builder.compile()

    result = graph.invoke(
        {
            "retry_count": 0,
            "workflow_status": "running",
        }
    )

    assert attempts["count"] == 2
    assert result["result"] == "success"
    assert result["workflow_status"] == "running"
    assert result["retryable_error"] is False
    assert result["error_message"] == ""
    assert result["failed_node"] == ""


def test_safe_node_keeps_failure_signals_from_node():
    def failing_node(state):
        return {
            "error_message": "Web search returned no results.",
            "failed_node": "failing_node",
            "retry_count": 1,
            "retryable_error": True,
            "workflow_status": "failed",
        }

    result = safe_node(failing_node, "failing_node")({"retry_count": 0})

    assert result["workflow_status"] == "failed"
    assert result["retryable_error"] is True
    assert result["retry_count"] == 1
    assert result["error_message"] == "Web search returned no results."


def test_safe_node_resets_retry_count_after_success():
    def ok_node(state):
        return {"result": "ok"}

    result = safe_node(ok_node, "ok_node")({"retry_count": 2})

    assert result["retry_count"] == 0


def test_backoff_grows_and_is_capped():
    from linkedin_ai_agent.graph.nodes import backoff_seconds

    assert backoff_seconds(1) == 2
    assert backoff_seconds(2) == 4
    assert backoff_seconds(10) == 10


def test_safe_node_waits_before_a_retry(monkeypatch):
    waits = []
    monkeypatch.setattr("time.sleep", lambda seconds: waits.append(seconds))

    def failing_node(state):
        raise Exception("503 Service Unavailable")

    result = safe_node(failing_node, "failing_node")({"retry_count": 0})

    assert result["retryable_error"] is True
    assert waits == [2]


def test_safe_node_does_not_wait_when_no_retries_left(monkeypatch):
    waits = []
    monkeypatch.setattr("time.sleep", lambda seconds: waits.append(seconds))

    def failing_node(state):
        raise Exception("503 Service Unavailable")

    result = safe_node(failing_node, "failing_node")({"retry_count": 2})

    assert result["retry_count"] == 3
    assert waits == []