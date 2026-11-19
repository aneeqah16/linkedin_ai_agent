from .state import LinkedInAgentState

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