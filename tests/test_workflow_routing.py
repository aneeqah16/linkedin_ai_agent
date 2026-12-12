from linkedin_ai_agent.graph.workflow import builder


def test_retry_goes_back_to_the_same_node():
    edges = {
        (edge.source, edge.target)
        for edge in builder.compile().get_graph().edges
    }

    assert ("writer_node", "writer_node") in edges
    assert ("verification", "verification") in edges
    assert ("writer_node", "planner_node") not in edges
    assert ("verification", "planner_node") not in edges