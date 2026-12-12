from .state import LinkedInAgentState

MAX_RETRIES = 2


def route_mode(state: LinkedInAgentState) -> str:
    if state.get("workflow_status") == "failed":
        return "failed"

    if state["mode"] == "manual":
        return "manual"

    if state["mode"] == "document":
        return "document"

    return "autonomous"

def route_critic(state: LinkedInAgentState) -> str:

    if state.get("workflow_status") == "failed":
        return "failed"

    critique = state.get("critique")

    if not critique or "decision" not in critique:
        return "failed"

    if critique["decision"] == "approved":

        if state["mode"] == "autonomous":
            return "autonomous_approved"

        return "approved"

    if state["revision_count"] >= 2:
        return "max_revisions_reached"

    if state["mode"] in ("manual", "document"):
        return "manual_review"

    return "needs_revision"



def route_human_decision(state: LinkedInAgentState) -> str:

    decision = state.get("human_decision")

    if decision == "approve":
        return "approved"

    elif decision == "revise":
        return "revise"

    elif decision == "reject":
        return "rejected"

    raise ValueError(f"Invalid human decision: {decision}")


def route_research_retry(state):

    if (
        state.get("retryable_error", False)
        and state.get("retry_count", 0) <= MAX_RETRIES
    ):
        return "retry"


    return "failed"


def route_after_research(state: LinkedInAgentState) -> str:

    if state.get("workflow_status") != "failed":
        return "continue"

    return route_research_retry(state)

def route_after_node(state: LinkedInAgentState) -> str:

    if state.get("workflow_status") != "failed":
        return "continue"

    if (
        state.get("retryable_error", False)
        and state.get("retry_count", 0) <= MAX_RETRIES
    ):
        return "retry"

    return "failed"