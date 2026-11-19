from .state import LinkedInAgentState


def input_node(state: LinkedInAgentState) -> LinkedInAgentState:
    print("Input received:", state["user_input"])

    return state