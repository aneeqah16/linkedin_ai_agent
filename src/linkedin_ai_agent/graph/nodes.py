from .state import LinkedInAgentState
from ..tools.web_search import search_web
from ..agents.research_analyst import analyze_research

def manual_node(state: LinkedInAgentState) -> LinkedInAgentState:
    print("Manual mode selected.")
    return state


def autonomous_node(state: LinkedInAgentState) -> LinkedInAgentState:
    print("Autonomous mode selected.")
    return state
def input_node(state: LinkedInAgentState) -> LinkedInAgentState:

    if state["mode"] not in ["manual", "autonomous"]:
        raise ValueError("Invalid mode!")

    if state["mode"] == "manual" and not state["user_input"].strip():
        raise ValueError("Input cannot be empty in manual mode!")

    mode = state["mode"]
    user_input = state["user_input"]

    return {"mode": mode, "user_input": user_input}

def research_node(state: LinkedInAgentState):

    query = state["user_input"]

    results = search_web(query)

    return {"research_results": results}

def analysis_node(state: LinkedInAgentState):

    query = state["user_input"]
    research_results = state["research_results"]

    analysis = analyze_research(query, research_results)

    return {"analyst_analysis": analysis}