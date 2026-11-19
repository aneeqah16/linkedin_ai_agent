from langgraph.graph import StateGraph, START, END

from .state import LinkedInAgentState
from .nodes import (
    input_node,
    manual_node,
    autonomous_node,
    research_node,
    analysis_node,
    planner_node,
)
from .edges import route_mode


builder = StateGraph(LinkedInAgentState)


builder.add_node("input_node", input_node)
builder.add_node("manual_node", manual_node)
builder.add_node("autonomous_node", autonomous_node)
builder.add_node("research_node", research_node)
builder.add_node("analysis_node", analysis_node)
builder.add_node("planner_node", planner_node)

builder.add_edge(START, "input_node")


builder.add_conditional_edges(
    "input_node",
    route_mode,
    {
        "manual": "manual_node",
        "autonomous": "autonomous_node",
    }
)


builder.add_edge("manual_node", "research_node")
builder.add_edge("research_node", "analysis_node")
builder.add_edge("analysis_node", "planner_node")
builder.add_edge("planner_node", END)
builder.add_edge("autonomous_node", END)


graph = builder.compile()