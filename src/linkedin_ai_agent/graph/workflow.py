
from langgraph.graph import StateGraph, START, END

from .state import LinkedInAgentState
from .nodes import (
    input_node,
    manual_node,
    autonomous_node,
    research_node,
    analysis_node,
    planner_node,
    writer_node,
    critic_node,
    approval_node,
    verification_node,
    safe_node,
    failure_node
)
from .edges import (
    route_mode,
    route_critic,
    route_human_decision,
    route_after_research,
    route_after_node
)
from .checkpointer import create_checkpointer


builder = StateGraph(LinkedInAgentState)

# Register nodes

builder.add_node(
    "input_node",
    safe_node(input_node, "input_node")
    
)
builder.add_node("manual_node", manual_node)

builder.add_node(
    "autonomous_node",
    safe_node(autonomous_node, "autonomous_node")
)

builder.add_node(
    "research_node",
    safe_node(research_node, "research_node")
)

builder.add_node(
    "analysis_node",
    safe_node(analysis_node, "analysis_node")
)

builder.add_node(
    "planner_node",
    safe_node(planner_node, "planner_node")
)

builder.add_node(
    "writer_node",
    safe_node(writer_node, "writer_node")
)

builder.add_node(
    "verification",
    safe_node(verification_node, "verification")
)

builder.add_node(
    "critic_node",
    safe_node(critic_node, "critic_node")
)

builder.add_node("approval_node", approval_node)
builder.add_node("failure_node", failure_node)


builder.add_edge("failure_node", END)

# Entry point
builder.add_edge(START, "input_node")


# Choose manual or autonomous mode
builder.add_conditional_edges(
    "input_node",
    route_mode,
    {
        "manual": "manual_node",
        "document": "manual_node",
        "autonomous": "autonomous_node",
        "failed": "failure_node"
    }
)


# Manual workflow
builder.add_edge("manual_node", "research_node")

# Autonomous workflow
builder.add_conditional_edges(
    "autonomous_node",
    route_after_node,
    {
        "continue": "research_node",
        "retry": "autonomous_node",
        "failed": "failure_node"
    }
)


# Shared content generation pipeline
builder.add_conditional_edges(
    "research_node",
    route_after_research,
    {
        "continue": "analysis_node",
        "retry": "research_node",
        "failed": "failure_node"
    }
)
# Analysis → Planner
builder.add_conditional_edges(
    "analysis_node",
    route_after_node,
    {
        "continue": "planner_node",
        "retry": "analysis_node",
        "failed": "failure_node"
    }
)

# Planner → Writer
builder.add_conditional_edges(
    "planner_node",
    route_after_node,
    {
        "continue": "writer_node",
        "retry": "planner_node",
        "failed": "failure_node"
    }
)

# Writer → Verification
builder.add_conditional_edges(
    "writer_node",
    route_after_node,
    {
        "continue": "verification",
        "retry": "writer_node",
        "failed": "failure_node"
    }
)

# Verification → Critic
builder.add_conditional_edges(
    "verification",
    route_after_node,
    {
        "continue": "critic_node",
        "retry": "verification",
        "failed": "failure_node"
    }
)


# Critic routing
builder.add_conditional_edges(
    "critic_node",
    route_critic,
    {
        "approved": "approval_node",
        "autonomous_approved": "approval_node",
        "manual_review": "approval_node",
        "needs_revision": "writer_node",
        "max_revisions_reached": "approval_node",
        "failed": "failure_node"
    }
)


# Human approval routing
builder.add_conditional_edges(
    "approval_node",
    route_human_decision,
    {
        "approved": END,
        "revise": "writer_node",
        "rejected": END
    }
)


def create_graph():
    conn, checkpointer = create_checkpointer()

    graph = builder.compile(checkpointer=checkpointer)

    return graph, conn
