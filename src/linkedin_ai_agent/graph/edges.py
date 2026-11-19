from .state import LinkedInAgentState


def route_mode(state: LinkedInAgentState) -> str:

    if state["mode"] == "manual":
        return "manual"

    return "autonomous"