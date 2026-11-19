from langgraph.graph import StateGraph , START, END
from .state import LinkedInAgentState
from .nodes import input_node

builder = StateGraph(LinkedInAgentState)
builder.add_node("input_node", input_node)
builder.add_edge(START, "input_node")
builder.add_edge("input_node", END)

graph = builder.compile()