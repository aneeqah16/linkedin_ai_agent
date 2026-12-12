from types import SimpleNamespace

from linkedin_ai_agent.graph import nodes


# -------------------------
# Mock strategist
# -------------------------
def mock_strategist(user_input):
    return SimpleNamespace(
        content_theme="AI Agents",
        target_audience="Junior AI engineers",
        content_angle="Why agentic workflows need control",
        content_format="Technical breakdown",
        content_direction="Explain agentic workflow control to junior AI engineers.",
        research_query="Agentic AI workflow control and reliability"
    )


# -------------------------
# Mock planner
# -------------------------
def mock_planner(**kwargs):
    print("\nPlanner received:")
    print(kwargs)

    return SimpleNamespace(
        model_dump=lambda: {
            "selected_angle": "Control in agentic workflows",
            "post_objective": "Educate junior AI engineers",
            "target_audience": kwargs["target_audience"],
            "key_points": ["Control", "Reliability", "Human oversight"],
            "post_structure": ["Hook", "Explanation", "Conclusion"],
            "hook_direction": "Start with a practical problem",
            "call_to_action": "Share your thoughts"
        }
    )


# -------------------------
# Mock writer
# -------------------------
def mock_writer(**kwargs):
    print("\nWriter received:")
    print(kwargs)

    return "Mock LinkedIn post generated successfully."


# Replace real functions with mocks
nodes.create_content_strategy = mock_strategist
nodes.plan_content = mock_planner
nodes.write_post = mock_writer


# -------------------------
# Execute nodes sequentially
# -------------------------
state = {
    "mode": "autonomous",
    "user_input": "Create insightful LinkedIn content about AI agents",
    "research_results": [{"source_id": "S1", "content": "Mock research"}],
    "analyst_analysis": "Mock analysis",
    "revision_count": 0
}

# Strategist
strategy_output = nodes.autonomous_node(state)
state.update(strategy_output)

print("\nStrategy output:")
print(strategy_output)


# Planner
state["research_query"] = strategy_output["research_query"]
planner_output = nodes.planner_node(state)
state.update(planner_output)

print("\nPlan output:")
print(planner_output)


# Writer
writer_output = nodes.writer_node(state)
state.update(writer_output)

print("\nGenerated post:")
print(state["generated_post"])


# -------------------------
# Assertions
# -------------------------
assert state["content_theme"] == "AI Agents"
assert state["target_audience"] == "Junior AI engineers"
assert state["content_angle"] == "Why agentic workflows need control"
assert state["content_format"] == "Technical breakdown"

assert state["content_plan"]["target_audience"] == "Junior AI engineers"

assert state["generated_post"] == "Mock LinkedIn post generated successfully."

print("\nALL MOCK PIPELINE CHECKS PASSED!")