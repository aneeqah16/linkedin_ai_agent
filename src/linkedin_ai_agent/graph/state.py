
from typing import TypedDict


class LinkedInAgentState(TypedDict):
    # Input
    mode: str
    user_input: str

    # Research and content generation
    research_results: list[dict]
    analyst_analysis: str
    content_plan: dict
    generated_post: str
    content_theme: str
    target_audience: str
    content_angle: str
    content_format: str
    content_direction: str
    research_query: str

    # Verification and critique
    claim_verification: dict
    critique: dict

    # Revision management
    revision_count: int

    # Human approval
    human_decision: str
    human_feedback: str
    approval_status: str

    # Workflow management
    workflow_status: str
    terminal_outcome: str

    # Error handling
    error_message: str
    failed_node: str
    retry_count: int
    retryable_error: bool

    # Document-based research (CRAG)
    document_id: str
    retrieval_outcome: str
    retrieval_grades: list[dict]
