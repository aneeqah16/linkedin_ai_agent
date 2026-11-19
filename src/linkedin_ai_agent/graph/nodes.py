from .state import LinkedInAgentState
from ..tools.web_search import search_web
from ..agents.research_analyst import analyze_research
from ..agents.content_planner import plan_content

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

def planner_node(state: LinkedInAgentState):

    print("Planner node executing...")

    plan = plan_content(
        query=state["user_input"],
        analyst_analysis=state["analyst_analysis"],
        research_results=state["research_results"],
    )

    print("Planner finished.")

    return {"content_plan": plan.model_dump()}