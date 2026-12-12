import re
import unicodedata
from .state import LinkedInAgentState
from ..tools.web_search import search_web
from ..agents.research_analyst import analyze_research
from ..agents.content_planner import plan_content
from ..agents.post_writer import write_post
from ..agents.content_critic import critique_post
from langgraph.types import interrupt
from ..agents.autonomous_strategist import create_content_strategy
from ..agents.claim_verifier import verify_claims
import time
from .edges import MAX_RETRIES
from ..document_research import gather_document_research
def is_retryable_error(error: Exception) -> bool:
    """
    Determines whether an exception is likely to be temporary.
    """

    error_name = type(error).__name__.lower()
    error_message = str(error).lower()

    # Check HTTP status codes when available.
    status_code = (
        getattr(error, "status_code", None)
        or getattr(error, "status", None)
        or getattr(error, "code", None)
    )

    if status_code is not None:
        try:
            status_code = int(status_code)

            # Rate limits and server errors may be temporary.
            if status_code == 429 or 500 <= status_code <= 599:
                return True

            # Client errors generally require a code or request fix.
            if 400 <= status_code <= 499:
                return False

        except (TypeError, ValueError):
            pass

    # Temporary network-related failures.
    retryable_terms = (
    "timeout",
    "connection",
    "temporary",
    "temporarily unavailable",
    "server error",
    "service unavailable",
    "rate limit",
    "too many requests",
)

    if any(term in error_name or term in error_message
           for term in retryable_terms):
        return True

    # Unknown errors are not retried automatically.
    return False


def handle_node_error(
    state: LinkedInAgentState,
    node_name: str,
    error: Exception
):

    retryable = is_retryable_error(error)

    return {
        "error_message": str(error),
        "failed_node": node_name,
        "retry_count": state.get("retry_count", 0) + 1,
        "retryable_error": retryable,
        "workflow_status": "failed"
    }

def backoff_seconds(retry_count: int) -> int:
    """Wait longer after each failure: 2s, 4s, 8s... capped at 10s."""
    return min(2 ** retry_count, 10)


def safe_node(node_function, node_name):
    def wrapper(state: LinkedInAgentState):
        try:
            result = {
                "error_message": "",
                "failed_node": "",
                "retryable_error": False,
                "retry_count": 0,
                "workflow_status": "running",
                **node_function(state),
            }

        except Exception as error:
            result = handle_node_error(state, node_name, error)

        if (
            result["workflow_status"] == "failed"
            and result["retryable_error"]
            and result["retry_count"] <= MAX_RETRIES
        ):
            time.sleep(backoff_seconds(result["retry_count"]))

        return result

    return wrapper
def manual_node(state: LinkedInAgentState) -> LinkedInAgentState:
    print("Manual mode selected.")
    return state


def autonomous_node(state: LinkedInAgentState):

    print("Autonomous strategist executing...")

    strategy = create_content_strategy(state["user_input"])

    print("Autonomous strategy generated.")

    return {
        "content_theme": strategy.content_theme,
        "target_audience": strategy.target_audience,
        "content_angle": strategy.content_angle,
        "content_format": strategy.content_format,
        "content_direction": strategy.content_direction,
        "research_query": strategy.research_query
    }
def input_node(state: LinkedInAgentState) -> LinkedInAgentState:

    if state["mode"] not in ["manual", "autonomous", "document"]:
        raise ValueError("Invalid mode!")

    if not state["user_input"].strip():
        raise ValueError("User input cannot be empty!")

    if state["mode"] == "document" and not state.get("document_id"):
        raise ValueError("Document mode needs a document_id!")

    mode = state["mode"]
    user_input = state["user_input"]

    return {
    "mode": mode,
    "user_input": user_input,
    "revision_count": 0
}
def research_node(state: LinkedInAgentState):

    if state["mode"] == "autonomous":
        query = state["research_query"]
    else:
        query = state["user_input"]

    print(f"Researching: {query}")

    document_details = {}

    if state["mode"] == "document":
        research = gather_document_research(state["document_id"], query)
        results = research["research_results"]
        document_details = {
            "retrieval_outcome": research["retrieval_outcome"],
            "retrieval_grades": research["retrieval_grades"],
        }
    else:
        results = search_web(query)

    if not results:
        return {
            "research_results": [],
            "error_message": "Web search returned no results.",
            "failed_node": "research_node",
            "retry_count": state.get("retry_count", 0) + 1,
            "retryable_error": True,
            "workflow_status": "failed",
            **document_details
        }

    return {
        "research_results": results,
        "error_message": "",
        "failed_node": "",
        "retry_count": 0,
        "retryable_error": False,
        "workflow_status": "research_completed",
        **document_details
    }


def analysis_node(state: LinkedInAgentState):

    if state["mode"] == "autonomous":
        query = state["research_query"]
    else:
        query = state["user_input"]

    research_results = state["research_results"]

    analysis = analyze_research(query, research_results)

    return {"analyst_analysis": analysis}


def planner_node(state: LinkedInAgentState):

    print("Planner node executing...")

    query = (
        state["research_query"]
        if state["mode"] == "autonomous"
        else state["user_input"]
    )

    plan = plan_content(
        query=query,
        analyst_analysis=state["analyst_analysis"],
        research_results=state["research_results"],
        content_direction=state.get("content_direction", ""),
        target_audience=state.get("target_audience", ""),
        content_angle=state.get("content_angle", ""),
        content_format=state.get("content_format", "")
    )

    print("Planner finished.")

    return {"content_plan": plan.model_dump()}

def writer_node(state: LinkedInAgentState):

    query = (
        state["research_query"]
        if state["mode"] == "autonomous"
        else state["user_input"]
    )

    previous_post = state.get("generated_post", "")
    critique = state.get("critique", {})
    human_feedback = state.get("human_feedback", "")

    post = write_post(
        query=query,
        content_plan=state["content_plan"],
        analyst_analysis=state["analyst_analysis"],
        research_results=state["research_results"],
        previous_post=previous_post,
        critique=critique,
        human_feedback=human_feedback,
        content_direction=state.get("content_direction", ""),
        target_audience=state.get("target_audience", ""),
        content_angle=state.get("content_angle", ""),
        content_format=state.get("content_format", "")
    )

    revision_count = state.get("revision_count", 0)

    if previous_post and critique:
        revision_count += 1

    return {
        "generated_post": post,
        "revision_count": revision_count,
        "human_feedback": ""
    }




def normalize_text(text: str) -> str:
    """Normalize text for tolerant evidence quote matching."""
    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()
    text = re.sub(r'\s+', ' ', text)
    text = text.replace("“", '"').replace("”", '"')
    text = text.replace("‘", "'").replace("’", "'")
    return text.strip()



def verification_node(state: LinkedInAgentState):
    verification = verify_claims(
        generated_post=state["generated_post"],
        research_results=state["research_results"]
    )

    verification_result = verification.model_dump()

    # Create a lookup of valid research sources.
    source_lookup = {
        result["source_id"]: result
        for result in state["research_results"]
    }

    for claim in verification_result["claims"]:
        valid_evidence = []
        invalid_evidence = []

        for evidence in claim.get("evidence", []):
            source_id = evidence["source_id"]
            quote = evidence["quote"]

            source = source_lookup.get(source_id)

            if source and quote and normalize_text(quote) in normalize_text(source["content"]):
                valid_evidence.append(evidence)
            else:
                invalid_evidence.append(evidence)

        claim["evidence"] = valid_evidence
        claim["invalid_evidence"] = invalid_evidence

        # No valid evidence means the claim cannot remain supported.
        if not valid_evidence:
            claim["status"] = "unsupported"
            claim["explanation"] += (
                " No valid evidence quote was found in the cited sources."
            )

    verification_result["has_unsupported_claims"] = any(
        claim["status"] == "unsupported"
        for claim in verification_result["claims"]
    )

    return {"claim_verification": verification_result}




def critic_node(state: LinkedInAgentState):

    query = (
        state["research_query"]
        if state.get("mode") == "autonomous"
        else state["user_input"]
    )

    critique = critique_post(
        query=query,
        content_plan=state["content_plan"],
        analyst_analysis=state["analyst_analysis"],
        research_results=state["research_results"],
        generated_post=state["generated_post"],
        claim_verification=state["claim_verification"]
    )

    critique_result = critique.model_dump()
        # Deterministic quality gate
    quality_dimensions = {
        "relevance_score": "relevance",
        "insight_score": "insight",
        "structure_score": "structure",
        "audience_fit_score": "audience fit",
    }

    low_scores = [
        dimension
        for score_key, dimension in quality_dimensions.items()
        if critique_result.get(score_key, 0) < 6
    ]

    if critique_result.get("overall_score", 0) < 7 or low_scores:
        critique_result["decision"] = "needs_revision"

        if low_scores:
            weakness = (
                f"Quality threshold not met: "
                f"{', '.join(low_scores)} score below 6/10."
            )

            if weakness not in critique_result["weaknesses"]:
                critique_result["weaknesses"].append(weakness)

            suggestion = (
                "Improve the following quality dimensions before approval: "
                f"{', '.join(low_scores)}."
            )

            if suggestion not in critique_result["improvement_suggestions"]:
                critique_result["improvement_suggestions"].append(suggestion)

        if critique_result.get("overall_score", 0) < 7:
            weakness = "Overall quality score is below the approval threshold of 7/10."

            if weakness not in critique_result["weaknesses"]:
                critique_result["weaknesses"].append(weakness)

    # Deterministic factual accuracy safeguard
    verification = state["claim_verification"]

    unsupported_claims = [
        claim
        for claim in verification.get("claims", [])
        if claim.get("status") == "unsupported"
    ]

    if unsupported_claims:
        critique_result["decision"] = "needs_revision"

        critique_result["weaknesses"].append(
            "The verification agent identified unsupported factual claims."
        )

        critique_result["improvement_suggestions"].append(
            "Revise or remove unsupported factual claims before approval."
        )

    # Deterministic safeguard for partially supported claims
    partially_supported_claims = [
        claim
        for claim in verification.get("claims", [])
        if claim.get("status") == "partially_supported"
    ]

    if partially_supported_claims and critique_result["decision"] == "approved":
        critique_result["decision"] = "needs_revision"

        critique_result["weaknesses"].append(
            "Some factual claims are only partially supported by the available evidence."
        )

        critique_result["improvement_suggestions"].append(
            "Narrow, qualify, or remove partially supported claims before approval."
        )

    # Deterministic safeguard for low-confidence claims
    low_confidence_claims = [
        claim
        for claim in verification.get("claims", [])
        if claim.get("confidence") == "low"
    ]

    if low_confidence_claims and critique_result["decision"] == "approved":
        critique_result["decision"] = "needs_revision"

        critique_result["weaknesses"].append(
            "Some factual claims have low verification confidence."
        )

        critique_result["improvement_suggestions"].append(
            "Improve the evidence, qualify, or remove low-confidence claims before approval."
        )

    # Deterministic safeguard for conflicting evidence
    conflicting_claims = [
        claim
        for claim in verification.get("claims", [])
        if claim.get("conflict_detected", False)
    ]

    if conflicting_claims and critique_result["decision"] == "approved":
        critique_result["decision"] = "needs_revision"

        critique_result["weaknesses"].append(
            "Some factual claims have conflicting evidence across sources."
        )

        critique_result["improvement_suggestions"].append(
            "Resolve conflicting evidence or qualify the claims before publishing."
        )

    # Determine workflow status
    workflow_status = "pending_review"

    if critique_result["decision"] == "approved":

        if state.get("mode", "manual") == "autonomous":
            workflow_status = "approved"
        else:
            workflow_status = "pending_review"

    elif state.get("revision_count", 0) >= 2:
        workflow_status = "revision_limit_reached"

    terminal_outcome = ""

    if workflow_status == "approved":
        terminal_outcome = "approved"

    elif workflow_status == "revision_limit_reached":
        terminal_outcome = "revision_limit_reached"

    return {
        "critique": critique_result,
        "workflow_status": workflow_status,
        "terminal_outcome": terminal_outcome
    }

def approval_node(state: LinkedInAgentState):

    decision = interrupt({
        "message": "Review the generated LinkedIn post",
        "post": state["generated_post"],
        "critique": state["critique"]
    })

    human_decision = decision["decision"]

    terminal_outcome = ""

    if human_decision == "approve":
        terminal_outcome = "approved"
        workflow_status = "approved"

    elif human_decision == "reject":
        terminal_outcome = "rejected"
        workflow_status = "rejected"

    else:
        workflow_status = "pending_review"

    return {
        "human_decision": human_decision,
        "human_feedback": decision.get("feedback", ""),
        "approval_status": human_decision,
        "terminal_outcome": terminal_outcome,
        "workflow_status": workflow_status
    }
def failure_node(state: LinkedInAgentState):
    """Records the final outcome when a workflow execution fails."""

    print(f"Workflow failed at: {state.get('failed_node', 'unknown node')}")

    return {
        "terminal_outcome": "failed",
        "workflow_status": "failed"
    }
