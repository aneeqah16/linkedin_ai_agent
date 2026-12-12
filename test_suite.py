
from langgraph.graph import StateGraph, START, END

from linkedin_ai_agent.graph.workflow import builder
from linkedin_ai_agent.graph.state import LinkedInAgentState
from linkedin_ai_agent.graph.edges import route_critic, route_after_research, route_research_retry
from linkedin_ai_agent.graph import nodes
from unittest.mock import patch
from src.linkedin_ai_agent.graph.nodes import verification_node, critic_node, safe_node, research_node, is_retryable_error



# =====================================================
# UTILITIES
# =====================================================

def print_result(name, passed, details=""):
    status = "PASSED" if passed else "FAILED"
    print(f"\n[{status}] {name}")

    if details:
        print(details)


def run_test(test):
    try:
        test()
        return True

    except Exception as e:
        import traceback

        print_result(test.__name__, False, str(e))
        traceback.print_exc()
        return False


# =====================================================
# MOCK OBJECTS
# =====================================================

class FakeCritique:

    def __init__(self, decision="approved"):
        self.decision = decision

    def model_dump(self):
        return {
            "overall_score": 9,
            "factual_accuracy": 9,
            "relevance": 9,
            "plan_alignment": 9,
            "hook_quality": 9,
            "readability": 9,
            "authenticity": 9,
            "strengths": ["Good content"],
            "weaknesses": [],
            "improvement_suggestions": [],
            "decision": self.decision,
            "relevance_score": 9,
            "insight_score": 9,
            "structure_score": 9,
            "audience_fit_score": 9,
        }


class FakeVerification:
    def model_dump(self):
        return {
            "claims": [
                {
                    "claim": "Example factual claim",
                    "status": "supported",
                    "evidence": [
                        {
                            "source_id": "S1",
                            "quote": "This source provides evidence for testing.",
                            "relevance_explanation": (
                                "The passage is used as test evidence."
                            )
                        }
                    ],
                    "explanation": "The claim has supporting evidence.",
                    "conflict_detected": False,
                    "conflict_explanation": "",
                    "confidence": "high",
                    "confidence_explanation": "The evidence is clear and directly relevant."


                }
            ],
            "overall_summary": "Test verification completed.",
            "has_unsupported_claims": False
        }


# Shared research source used by tests.
# The verifier cites S1, so S1 must actually exist.
FAKE_RESEARCH = [
    {
        "source_id": "S1",
        "title": "Test Source",
        "url": "https://example.com",
        "content": "This source provides evidence for testing.",
        "score": 1.0,
        "published_date": None
    }
]


# =====================================================
# TEST 1: GRAPH COMPILATION
# =====================================================

def test_graph_compilation():

    graph = builder.compile()

    assert graph is not None

    print_result(
        "Graph compilation",
        True,
        "LangGraph compiled successfully."
    )


# =====================================================
# TEST 2: VERIFICATION NODE
# =====================================================

def test_verification_node():

    original_verifier = nodes.verify_claims

    try:
        nodes.verify_claims = lambda **kwargs: FakeVerification()

        result = nodes.verification_node({
            "generated_post": "AI agents can automate software tasks.",
            "research_results": FAKE_RESEARCH
        })

        verification = result["claim_verification"]

        assert len(verification["claims"]) == 1
        assert verification["claims"][0]["status"] == "supported"
        assert verification["claims"][0]["evidence"][0]["source_id"] == "S1"
        assert verification["claims"][0]["invalid_evidence"] == []
        assert verification["has_unsupported_claims"] is False

        print_result(
            "Verification node",
            True,
            "Verification result successfully stored in graph state."
        )

    finally:
        nodes.verify_claims = original_verifier


# =====================================================
# TEST 3: CRITIC RECEIVES VERIFICATION
# =====================================================

def test_critic_receives_verification():

    original_critic = nodes.critique_post
    original_verifier = nodes.verify_claims

    captured = {}

    def mock_critic(**kwargs):
        captured.update(kwargs)
        return FakeCritique("approved")

    try:
        nodes.critique_post = mock_critic
        nodes.verify_claims = lambda **kwargs: FakeVerification()

        verification_result = nodes.verification_node({
            "generated_post": "AI agents can automate software tasks.",
            "research_results": FAKE_RESEARCH
        })

        result = nodes.critic_node({
            "user_input": "AI agents",
            "content_plan": {},
            "analyst_analysis": "Test analysis",
            "research_results": FAKE_RESEARCH,
            "generated_post": "AI agents can automate software tasks.",
            "claim_verification": verification_result["claim_verification"]
        })

        assert "claim_verification" in captured
        assert captured["claim_verification"] == verification_result["claim_verification"]
        assert result["critique"]["decision"] == "approved"

        print_result(
            "Critic receives verification",
            True,
            "Critic successfully received the verification report."
        )

    finally:
        nodes.critique_post = original_critic
        nodes.verify_claims = original_verifier


# =====================================================
# TEST 4: RE-VERIFICATION AFTER REVISION
# =====================================================

def test_reverification_after_revision():

    original_verifier = nodes.verify_claims
    original_critic = nodes.critique_post

    verification_calls = []
    post_versions = []
    decisions = iter(["needs_revision", "approved"])

    def fake_writer(state):

        version = len(post_versions) + 1
        post = f"Test post version {version}"

        post_versions.append(post)

        return {
            "generated_post": post
        }

    def mock_verifier(**kwargs):

        verification_calls.append(kwargs["generated_post"])

        return FakeVerification()

    def mock_critic(**kwargs):

        return FakeCritique(next(decisions, "approved"))

    try:
        nodes.verify_claims = mock_verifier
        nodes.critique_post = mock_critic

        test_builder = StateGraph(LinkedInAgentState)

        test_builder.add_node("writer", fake_writer)
        test_builder.add_node("verification", nodes.verification_node)
        test_builder.add_node("critic", nodes.critic_node)

        test_builder.add_edge(START, "writer")
        test_builder.add_edge("writer", "verification")
        test_builder.add_edge("verification", "critic")

        test_builder.add_conditional_edges(
            "critic",
            route_critic,
            {
                "approved": END,
                "autonomous_approved": END,
                "needs_revision": "writer",
                "max_revisions_reached": END
            }
        )

        test_graph = test_builder.compile()

        result = test_graph.invoke({
            "mode": "autonomous",
            "user_input": "Test topic",
            "research_query": "Test research query",
            "research_results": FAKE_RESEARCH,
            "analyst_analysis": "Test analysis",
            "content_plan": {},
            "generated_post": "",
            "claim_verification": {},
            "critique": {},
            "revision_count": 0
        })

        assert len(verification_calls) == 2
        assert len(post_versions) == 2
        assert result["critique"]["decision"] == "approved"

        print_result(
            "Re-verification after revision",
            True,
            "Verifier executed twice: initial post and revised post."
        )

    finally:
        nodes.verify_claims = original_verifier
        nodes.critique_post = original_critic


# =====================================================
# TEST 5: UNSUPPORTED CLAIM SAFEGUARD
# =====================================================

def test_unsupported_claim_safeguard():

    original_critic = nodes.critique_post

    def mock_critic(**kwargs):
        return FakeCritique("approved")

    try:
        nodes.critique_post = mock_critic

        verification = {
            "claims": [
        {
            "claim": "An unsupported factual claim.",
            "status": "unsupported",
            "evidence": [],
            "invalid_evidence": [],
            "explanation": "No supporting evidence found."
        }
    ],
        "overall_summary": "An unsupported claim was identified.",
        "has_unsupported_claims": True
}
        result = nodes.critic_node({
            "user_input": "Test topic",
            "content_plan": {},
            "analyst_analysis": "Test analysis",
            "research_results": [],
            "generated_post": "A test post.",
            "claim_verification": verification
        })

        assert result["critique"]["decision"] == "needs_revision"

        print_result(
            "Unsupported claim safeguard",
            True,
            "Python overrode the Critic's approval."
        )

    finally:
        nodes.critique_post = original_critic

def test_conflict_safeguard():
    verification = {
        "claims": [
            {
                "claim": "A conflicting factual claim.",
                "status": "supported",
                "evidence": [
                    {
                        "source_id": "S1",
                        "quote": "Evidence from source one.",
                        "relevance_explanation": "Test evidence."
                    },
                    {
                        "source_id": "S2",
                        "quote": "Evidence from source two.",
                        "relevance_explanation": "Contradictory test evidence."
                    }
                ],
                "explanation": "Evidence exists.",
                "conflict_detected": True,
                "conflict_explanation": "The two sources disagree."
            }
        ],
        "overall_summary": "Conflicting evidence detected.",
        "has_unsupported_claims": False
    }

    critique = FakeCritique(decision="approved")

    state = {
        "user_input": "Test topic",
        "content_plan": {},
        "analyst_analysis": "",
        "research_results": FAKE_RESEARCH,
        "generated_post": "Test post.",
        "claim_verification": verification
    }

    with patch.object(
        nodes,
        "critique_post",
        return_value=critique
    ):
        result = nodes.critic_node(state)

    assert result["critique"]["decision"] == "needs_revision"

    assert any(
        "conflicting evidence" in weakness.lower()
        for weakness in result["critique"]["weaknesses"]
    )

    print("Python overrode approval due to conflicting evidence.")


# =====================================================
# TEST 6: SOURCE REFERENCE VALIDATION
# =====================================================

def test_source_reference_validation():
    from unittest.mock import patch

    class InvalidEvidenceVerification:
        def model_dump(self):
            return {
                "claims": [
                    {
                        "claim": "Claim with valid evidence",
                        "status": "supported",
                        "evidence": [
                            {
                                "source_id": "S1",
                                "quote": "This source provides evidence for testing.",
                                "relevance_explanation": "Valid test evidence."
                            }
                        ],
                        "explanation": "Evidence supplied."
                    },
                    {
                        "claim": "Claim with invalid quote",
                        "status": "supported",
                        "evidence": [
                            {
                                "source_id": "S1",
                                "quote": "This sentence does not exist in the source.",
                                "relevance_explanation": "Invalid test evidence."
                            }
                        ],
                        "explanation": "Evidence supplied."
                    },
                    {
                        "claim": "Claim with invalid source",
                        "status": "supported",
                        "evidence": [
                            {
                                "source_id": "S99",
                                "quote": "This source provides evidence for testing.",
                                "relevance_explanation": "Invalid source reference."
                            }
                        ],
                        "explanation": "Evidence supplied."
                    }
                ],
                "overall_summary": "Validation test.",
                "has_unsupported_claims": False
            }

    state = {
        "generated_post": "Test post.",
        "research_results": FAKE_RESEARCH
    }

    with patch.object(
        nodes,
        "verify_claims",
        return_value=InvalidEvidenceVerification()
    ):
        result = nodes.verification_node(state)

    claims = result["claim_verification"]["claims"]

    assert len(claims[0]["evidence"]) == 1
    assert len(claims[0]["invalid_evidence"]) == 0
    assert claims[0]["status"] == "supported"

    assert len(claims[1]["evidence"]) == 0
    assert len(claims[1]["invalid_evidence"]) == 1
    assert claims[1]["status"] == "unsupported"

    assert len(claims[2]["evidence"]) == 0
    assert len(claims[2]["invalid_evidence"]) == 1
    assert claims[2]["status"] == "unsupported"

    assert result["claim_verification"]["has_unsupported_claims"] is True

    print("Valid quotes retained; invalid quotes and source IDs rejected.")
def test_normalized_evidence_matching():
    class NormalizedEvidenceVerification:
        def model_dump(self):
            return {
                "claims": [
                    {
                        "claim": "Human judgment changes the outcome.",
                        "status": "supported",
                        "evidence": [
                            {
                                "source_id": "S1",
                                "quote": (
                                    "Where does human judgment change "
                                    "the outcome in ways the agent can't replicate?"
                                ),
                                "relevance_explanation": "Directly relevant evidence.",
                            }
                        ],
                        "explanation": "The claim is supported.",
                        "conflict_detected": False,
                        "conflict_explanation": "",
                        "confidence": "high",
                        "confidence_explanation": "Direct evidence.",
                    }
                ],
                "overall_summary": "Test completed.",
                "has_unsupported_claims": False,
            }

    source = {
        "source_id": "S1",
        "title": "Normalization Test Source",
        "url": "https://example.com",
        "content": (
            "Not: “Should a human check this?” > But: "
            "“Where does human judgment change the outcome "
            "in ways the agent can’t replicate?”"
        ),
        "score": 1.0,
        "published_date": None,
    }

    with patch.object(
        nodes,
        "verify_claims",
        return_value=NormalizedEvidenceVerification(),
    ):
        result = nodes.verification_node({
            "generated_post": "Human judgment changes outcomes.",
            "research_results": [source],
        })

    claim = result["claim_verification"]["claims"][0]

    assert claim["status"] == "supported"
    assert len(claim["evidence"]) == 1
    assert claim["invalid_evidence"] == []
    assert result["claim_verification"]["has_unsupported_claims"] is False

    print("Normalized evidence matching correctly validated.")


def test_confidence_assessment():
    fake_verification = FakeVerification()

    with patch(
        "src.linkedin_ai_agent.graph.nodes.verify_claims",
        return_value=fake_verification
    ):
        verification = verification_node({
            "generated_post": "Test post",
            "research_results": FAKE_RESEARCH
        })

    claim = verification["claim_verification"]["claims"][0]

    assert claim["confidence"] in ["low", "medium", "high"]
    assert isinstance(claim["confidence_explanation"], str)
    assert claim["confidence_explanation"].strip() != ""

    print("Confidence level and explanation validated.")

def test_low_confidence_safeguard():
    state = {
        "user_input": "Test query",
        "content_plan": {},
        "analyst_analysis": "Test analysis",
        "research_results": FAKE_RESEARCH,
        "generated_post": "Test post",
        "claim_verification": {
            "claims": [
                {
                    "claim": "Test factual claim",
                    "status": "supported",
                    "evidence": [],
                    "explanation": "Evidence exists.",
                    "conflict_detected": False,
                    "conflict_explanation": "",
                    "confidence": "low",
                    "confidence_explanation": "Evidence is ambiguous."
                }
            ],
            "has_unsupported_claims": False
        }
    }

    with patch(
        "src.linkedin_ai_agent.graph.nodes.critique_post",
        return_value=FakeCritique(decision="approved")
    ):
        result = critic_node(state)

    assert result["critique"]["decision"] == "needs_revision"

    assert any(
        "low verification confidence" in weakness
        for weakness in result["critique"]["weaknesses"]
    )

    print("Python overrode approval due to low confidence.")

def test_partially_supported_safeguard():
    state = {
        "user_input": "Test query",
        "content_plan": {},
        "analyst_analysis": "Test analysis",
        "research_results": FAKE_RESEARCH,
        "generated_post": "Test post",
        "claim_verification": {
            "claims": [
                {
                    "claim": "Test factual claim",
                    "status": "partially_supported",
                    "evidence": [],
                    "explanation": "Only some aspects are supported.",
                    "conflict_detected": False,
                    "conflict_explanation": "",
                    "confidence": "medium",
                    "confidence_explanation": "Evidence is incomplete."
                }
            ],
            "has_unsupported_claims": False
        }
    }

    with patch(
        "src.linkedin_ai_agent.graph.nodes.critique_post",
        return_value=FakeCritique(decision="approved")
    ):
        result = critic_node(state)

    assert result["critique"]["decision"] == "needs_revision"

    assert any(
        "partially supported" in weakness
        for weakness in result["critique"]["weaknesses"]
    )

    print("Python overrode approval due to partial support.")

def test_revision_limit_status():
    state = {
        "mode": "manual",
        "user_input": "Test query",
        "content_plan": {},
        "analyst_analysis": "Test analysis",
        "research_results": FAKE_RESEARCH,
        "generated_post": "Test post",
        "revision_count": 2,
        "claim_verification": {
            "claims": [],
            "has_unsupported_claims": False
        }
    }

    with patch(
        "src.linkedin_ai_agent.graph.nodes.critique_post",
        return_value=FakeCritique(decision="needs_revision")
    ):
        result = critic_node(state)

    assert result["workflow_status"] == "revision_limit_reached"
    assert result["critique"]["decision"] == "needs_revision"

    print("Revision limit status correctly recorded.")

def test_research_failure_handling():

    def failing_node(state):
        raise RuntimeError("Simulated research failure")

    wrapped = safe_node(failing_node, "research_node")

    result = wrapped({})

    assert result["error_message"] == "Simulated research failure"
    assert result["failed_node"] == "research_node"
    assert result["workflow_status"] == "failed"

    print("Research failure correctly captured.")


def test_research_failure_routing():

    failed_state = {
        "workflow_status": "failed"
    }

    successful_state = {
        "workflow_status": "pending_review"
    }

    assert route_after_research(failed_state) == "failed"
    assert route_after_research(successful_state) == "continue"

    print("Research failure routing correctly tested.")

def test_empty_research_results():

    state = {
        "mode": "manual",
        "user_input": "Test query",
        "retry_count": 0
    }

    with patch(
        "src.linkedin_ai_agent.graph.nodes.search_web",
        return_value=[]
    ):
        result = research_node(state)

    assert result["research_results"] == []
    assert result["workflow_status"] == "failed"
    assert result["failed_node"] == "research_node"
    assert result["error_message"] == "Web search returned no results."

    assert result["retry_count"] == 1
    assert result["retryable_error"] is True

    assert route_after_research(result) == "retry"

    print("Empty research results correctly trigger a retry.")

def test_research_retry_routing():

    first_retry = {
        "retryable_error": True,
        "retry_count": 1
    }

    second_retry = {
        "retryable_error": True,
        "retry_count": 2
    }

    retry_limit_reached = {
        "retryable_error": True,
        "retry_count": 3
    }

    non_retryable = {
        "retryable_error": False,
        "retry_count": 1
    }

    assert route_research_retry(first_retry) == "retry"
    assert route_research_retry(second_retry) == "retry"
    assert route_research_retry(retry_limit_reached) == "failed"
    assert route_research_retry(non_retryable) == "failed"

    print("Research retry limits correctly enforced.")

def test_actual_research_retry_loop():

    attempts = {"count": 0}

    def mock_research(state):

        attempts["count"] += 1

        if attempts["count"] < 3:
            raise RuntimeError("Temporary research failure")

        return {
            "research_results": [
                {"source_id": "S1", "content": "Mock research evidence"}
            ],
            "error_message": "",
            "failed_node": "",
            "retryable_error": False,
            "workflow_status": "research_completed"
        }

    def mock_analysis(state):
        return {"workflow_status": "analysis_reached"}

    test_builder = StateGraph(LinkedInAgentState)

    test_builder.add_node(
        "research_node",
        safe_node(mock_research, "research_node")
    )

    test_builder.add_node("analysis_node", mock_analysis)

    test_builder.add_edge(START, "research_node")

    test_builder.add_conditional_edges(
        "research_node",
        route_after_research,
        {
            "continue": "analysis_node",
            "retry": "research_node",
            "failed": END
        }
    )

    test_builder.add_edge("analysis_node", END)

    test_graph = test_builder.compile()

    result = test_graph.invoke({
        "retry_count": 0,
        "workflow_status": "pending_review"
    })

    assert attempts["count"] == 3
    assert result["workflow_status"] == "analysis_reached"
    assert len(result["research_results"]) == 1
    assert result["retry_count"] == 0

    print("Actual research retry loop correctly tested.")

def test_research_retry_exhaustion():

    attempts = {"count": 0}

    def always_failing_research(state):
        attempts["count"] += 1
        raise RuntimeError("Research service unavailable")

    test_builder = StateGraph(LinkedInAgentState)

    test_builder.add_node(
        "research_node",
        safe_node(always_failing_research, "research_node")
    )

    test_builder.add_edge(START, "research_node")

    test_builder.add_conditional_edges(
        "research_node",
        route_after_research,
        {
            "continue": END,
            "retry": "research_node",
            "failed": END
        }
    )

    test_graph = test_builder.compile()

    result = test_graph.invoke({
        "retry_count": 0,
        "workflow_status": "pending_review"
    })

    assert attempts["count"] == 3
    assert result["retry_count"] == 3
    assert result["workflow_status"] == "failed"
    assert result["failed_node"] == "research_node"
    assert result["error_message"] == "Research service unavailable"

    print("Research retry exhaustion correctly handled.")

def test_timeout_is_retryable():

    error = TimeoutError("Request timed out")

    assert is_retryable_error(error) is True

    print("Timeout correctly classified as retryable.")

def test_rate_limit_is_retryable():

    class FakeAPIError(Exception):
        status_code = 429

    error = FakeAPIError("Too many requests")

    assert is_retryable_error(error) is True

    print("Rate limit correctly classified as retryable.")

def test_server_error_is_retryable():

    class FakeAPIError(Exception):
        status_code = 503

    error = FakeAPIError("Service unavailable")

    assert is_retryable_error(error) is True

    print("Server error correctly classified as retryable.")

def test_authentication_error_not_retryable():

    class FakeAPIError(Exception):
        status_code = 401

    error = FakeAPIError("Invalid API key")

    assert is_retryable_error(error) is False

    print("Authentication error correctly classified.")

def test_invalid_request_not_retryable():

    class FakeAPIError(Exception):
        status_code = 400

    error = FakeAPIError("Invalid request")

    assert is_retryable_error(error) is False

    print("Invalid request correctly classified.")

def test_unknown_error_not_retryable():

    error = RuntimeError("Unexpected application error")

    assert is_retryable_error(error) is False

    print("Unknown error safely classified as non-retryable.")

def test_quality_score_safeguard():

    state = {
        "mode": "manual",
        "user_input": "Test query",
        "content_plan": {},
        "analyst_analysis": "Test analysis",
        "research_results": [],
        "generated_post": "A test post.",
        "revision_count": 0,
        "claim_verification": {
            "claims": [],
            "has_unsupported_claims": False
        }
    }

    class LowQualityCritique:

        def model_dump(self):
            return {
                "overall_score": 8,
                "relevance_score": 8,
                "insight_score": 4,
                "structure_score": 8,
                "audience_fit_score": 8,
                "factual_accuracy": "Good",
                "relevance": "Good",
                "plan_alignment": "Good",
                "hook_quality": "Good",
                "readability": "Good",
                "authenticity": "Good",
                "strengths": ["Readable post"],
                "weaknesses": [],
                "improvement_suggestions": [],
                "decision": "approved"
            }

    with patch.object(
        nodes,
        "critique_post",
        return_value=LowQualityCritique()
    ):
        result = nodes.critic_node(state)

    assert result["critique"]["decision"] == "needs_revision"

    assert any(
        "insight" in weakness.lower()
        for weakness in result["critique"]["weaknesses"]
    )

    print("Python correctly overrode approval due to low insight score.")

def test_critic_uses_research_query_in_autonomous_mode():

    original_critic = nodes.critique_post
    original_verifier = nodes.verify_claims

    captured = {}

    def mock_critic(**kwargs):
        captured.update(kwargs)
        return FakeCritique("approved")

    try:
        nodes.critique_post = mock_critic
        nodes.verify_claims = lambda **kwargs: FakeVerification()

        verification_result = nodes.verification_node({
            "generated_post": "AI agents can automate software tasks.",
            "research_results": FAKE_RESEARCH
        })

        nodes.critic_node({
            "mode": "autonomous",
            "user_input": "broad idea",
            "research_query": "specific research query",
            "content_plan": {},
            "analyst_analysis": "Test analysis",
            "research_results": FAKE_RESEARCH,
            "generated_post": "AI agents can automate software tasks.",
            "claim_verification": verification_result["claim_verification"]
        })

        assert captured["query"] == "specific research query"

    finally:
        nodes.critique_post = original_critic
        nodes.verify_claims = original_verifier

# =====================================================
# MAIN TEST RUNNER
# =====================================================

def main():

    print("=" * 55)
    print("LINKEDIN AI AGENT - CREDIT-FREE TESTS")
    print("=" * 55)

    tests = [
    ("Graph compilation", test_graph_compilation),
    ("Verification node", test_verification_node),
    ("Critic receives verification", test_critic_receives_verification),
    ("Re-verification after revision", test_reverification_after_revision),
    ("Unsupported claim safeguard", test_unsupported_claim_safeguard),
    ("Source reference validation", test_source_reference_validation),
    ("Normalized evidence matching", test_normalized_evidence_matching),
    ("Conflict safeguard", test_conflict_safeguard),
    ("Confidence assessment", test_confidence_assessment),
    ("Low-confidence safeguard", test_low_confidence_safeguard),
    ("Partially-supported safeguard", test_partially_supported_safeguard),
    ("Revision limit status", test_revision_limit_status),
    ("Research failure handling", test_research_failure_handling),
    ("Research failure routing", test_research_failure_routing),
    ("Empty research results", test_empty_research_results),
    ("Research retry routing", test_research_retry_routing),
    ("Actual research retry loop", test_actual_research_retry_loop),
    ("Research retry exhaustion", test_research_retry_exhaustion),
    ("Timeout classification", test_timeout_is_retryable),
    ("Rate limit classification", test_rate_limit_is_retryable),
    ("Server error classification", test_server_error_is_retryable),
    ("Authentication error classification", test_authentication_error_not_retryable),
    ("Invalid request classification", test_invalid_request_not_retryable),
    ("Unknown error classification", test_unknown_error_not_retryable),
    ("Quality Score Safeguard", test_quality_score_safeguard)
]

    passed = 0
    failed = 0

    for test_name, test_function in tests:
        if run_test(test_function):
            passed += 1
        else:
            failed += 1

    print("\n" + "=" * 55)
    print("TEST SUMMARY")
    print("=" * 55)

    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {len(tests)}")

    if failed:
        print("\nSome tests failed. Review the tracebacks above.")
    else:
        print("\nAll credit-free tests passed!")


if __name__ == "__main__":
    main()
