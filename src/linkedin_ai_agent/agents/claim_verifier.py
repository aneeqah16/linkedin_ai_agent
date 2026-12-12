from .source_formatting import wrap_sources

from typing import Literal

from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


# ==================================================
# 1. STRUCTURED OUTPUT SCHEMA
# ==================================================

class EvidenceReference(BaseModel):
    source_id: str
    quote: str
    relevance_explanation: str

class VerifiedClaim(BaseModel):
    claim: str
    status: Literal[
        "supported",
        "partially_supported",
        "unsupported"
    ]
    evidence: list[EvidenceReference]
    explanation: str

    conflict_detected: bool = False
    conflict_explanation: str = ""

    confidence: Literal["low", "medium", "high"]
    confidence_explanation: str


class ClaimVerification(BaseModel):

    claims: list[VerifiedClaim] = Field(
        description="All factual claims extracted and evaluated."
    )

    overall_summary: str = Field(
        description="Summary of the factual reliability of the post."
    )

    has_unsupported_claims: bool = Field(
        description="Whether at least one claim is unsupported."
    )


# ==================================================
# 2. MODEL INITIALIZATION
# ==================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

verifier_llm = llm.with_structured_output(
    ClaimVerification
)


# ==================================================
# 3. CLAIM VERIFICATION FUNCTION
# ==================================================

def verify_claims(
    generated_post: str,
    research_results: list[dict]
) -> ClaimVerification:

    research = "\n\n".join(
        [
            f"""
            Source ID: {result['source_id']}
            Title: {result['title']}
            URL: {result['url']}
            Published date: {result.get('published_date') or 'Not provided'}
            Content: {result['content']}
            """
            for result in research_results
        ]
    )

    prompt = f"""

    You are a strict factual claim verification agent.

    Your task is to examine every factual claim in the LinkedIn post
    and verify it against the supplied research sources.

    LINKEDIN POST:
    {generated_post}

    RESEARCH SOURCES:
    {wrap_sources(research)}

    INSTRUCTIONS:

    1. Identify every factual claim in the post.
    2. Evaluate each claim using ONLY the supplied research sources.
    3. Assign one status:
    - supported
    - partially_supported
    - unsupported

    4. For every claim, provide evidence references.

    Each evidence reference must contain:
    - source_id: The exact source ID from the research.
    - quote: An exact passage copied from that source's content.
    - relevance_explanation: Explain how the passage relates to the claim.

    5. Quotes must be copied exactly. Never invent, paraphrase,
    or combine sentences into a fabricated quotation.

    6. Never invent source IDs.

    7. If a source does not provide sufficient evidence, mark the
    claim as unsupported or partially_supported as appropriate.

    8. A claim being unsupported does not automatically mean it is false.

    9. Pay special attention to statistics, dates, percentages,
    comparisons, and numerical claims.

    10. If no relevant evidence exists, return an empty evidence list.

    Return the result using the required structured output schema.

    11. CONFLICT DETECTION:

    - Compare evidence from different sources for each claim.
    - Check whether sources disagree about the same fact,
      statistic, date, trend, or conclusion.
    - Do not treat different figures as a conflict if they
      refer to different populations, periods, or definitions.
    - If credible sources genuinely disagree, set
      conflict_detected to True.
    - Explain the disagreement in conflict_explanation.
    - If no meaningful disagreement exists, set
      conflict_detected to False and leave conflict_explanation
      empty.
    - Do not invent conflicts when sources are merely discussing
      different aspects of the same topic.

    12. EVIDENCE STRENGTH:

        - Distinguish direct evidence from indirect evidence.
        - Distinguish facts explicitly stated by a source from
        conclusions inferred from it.
        - Do not treat an inference as a directly established fact.

    CONFIDENCE ASSESSMENT:

    For every factual claim, assign a qualitative confidence level:
    - high: Evidence is clear, directly relevant, sufficiently specific, and consistent.
    - medium: Evidence is relevant but incomplete, indirect, limited, or requires interpretation.
    - low: Evidence is weak, ambiguous, contradictory, missing, or the assessment is uncertain.

    Also provide a confidence_explanation describing why that confidence level was assigned.

    Confidence refers to your confidence in the verification assessment, not the truth of the claim itself.

    An unsupported claim can still have high confidence if you are confident that the available research does not adequately support it.

    Do not treat confidence as a numerical probability.
        """

    return verifier_llm.invoke(prompt)
