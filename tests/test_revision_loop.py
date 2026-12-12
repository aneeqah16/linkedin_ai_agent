from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from linkedin_ai_agent.graph.edges import route_critic


class GraphState(TypedDict):
    mode: str
    revision_count: int
    generated_post: str
    critique: dict


writer_calls = 0
critic_calls = 0


def fake_writer(state: GraphState):
    global writer_calls
    writer_calls += 1

    revision_count = state["revision_count"]

    if state.get("generated_post"):
        revision_count += 1

    return {
        "generated_post": f"Draft {writer_calls}",
        "revision_count": revision_count,
    }


def fake_critic(state: GraphState):
    global critic_calls
    critic_calls += 1

    return {"critique": {"decision": "needs_revision"}}


def test_revision_limit():
    global writer_calls, critic_calls

    writer_calls = 0
    critic_calls = 0

    builder = StateGraph(GraphState)

    builder.add_node("writer_node", fake_writer)
    builder.add_node("critic_node", fake_critic)

    builder.add_edge(START, "writer_node")
    builder.add_edge("writer_node", "critic_node")

    builder.add_conditional_edges(
        "critic_node",
        route_critic,
        {
            "needs_revision": "writer_node",
            "max_revisions_reached": END,
            "approved": END,
            "autonomous_approved": END,
        },
    )

    test_graph = builder.compile()

    result = test_graph.invoke({
        "mode": "autonomous",
        "revision_count": 0,
        "generated_post": "",
        "critique": {},
    })

    assert writer_calls == 3
    assert critic_calls == 3
    assert result["revision_count"] == 2
    assert result["generated_post"] == "Draft 3"

    def test_critic_approval_routing():

        manual_state = {
            "mode": "manual",
            "revision_count": 0,
            "generated_post": "Test post",
            "critique": {"decision": "approved"},
        }

        autonomous_state = {
            "mode": "autonomous",
            "revision_count": 0,
            "generated_post": "Test post",
            "critique": {"decision": "approved"},
        }

        assert route_critic(manual_state) == "approved"
        assert route_critic(autonomous_state) == "autonomous_approved"