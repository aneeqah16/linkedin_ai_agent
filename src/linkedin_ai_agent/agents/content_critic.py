from .source_formatting import wrap_sources
from typing import Literal

from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()
class ContentCritique(BaseModel):

    overall_score: int = Field(
        ge=1,
        le=10,
        description="Overall quality score of the LinkedIn post from 1 to 10"
    )

    relevance_score: int = Field(
        ge=1,
        le=10,
        description="How well the post fulfils the original user's objective"
    )

    insight_score: int = Field(
        ge=1,
        le=10,
        description="How original, insightful and non-generic the post is"
    )

    structure_score: int = Field(
        ge=1,
        le=10,
        description="How well the post is structured, organized and flows"
    )

    audience_fit_score: int = Field(
        ge=1,
        le=10,
        description="How effectively the post communicates to its intended audience"
    )

    factual_accuracy: str = Field(
        description="Evaluation of whether claims are supported by the provided research"
    )

    relevance: str = Field(
        description="Evaluation of how relevant the post is to the original topic"
    )

    plan_alignment: str = Field(
        description="Evaluation of how well the post follows the content plan"
    )

    hook_quality: str = Field(
        description="Evaluation of how engaging and effective the opening hook is"
    )

    readability: str = Field(
        description="Evaluation of clarity, flow, and readability"
    )

    authenticity: str = Field(
        description="Evaluation of whether the post sounds natural and avoids fabricated personal experiences"
    )

    strengths: list[str] = Field(
        description="The strongest aspects of the post"
    )

    weaknesses: list[str] = Field(
        description="The problems identified in the post"
    )

    improvement_suggestions: list[str] = Field(
        description="Specific and actionable suggestions for improving the post"
    )

    decision: Literal["approved", "needs_revision"] = Field(
        description="Whether the post is ready or requires revision"
    )
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

critic_llm = llm.with_structured_output(ContentCritique)

def critique_post(
    query: str,
    content_plan: dict,
    analyst_analysis: str,
    research_results: list[dict],
    generated_post: str,
    claim_verification: dict
):
    research = "\n\n".join([
        f"Title: {result['title']}\n"
        f"URL: {result['url']}\n"
        f"Content: {result['content']}"
        for result in research_results
    ])

    prompt = f"""
    You are a strict but constructive LinkedIn content quality evaluator.

    Your job is to determine whether a post is genuinely valuable, insightful,
    well-structured, audience-appropriate and factually responsible.

    ORIGINAL USER QUERY:
    {query}

    RESEARCH RESULTS:
    {wrap_sources(research)}

    RESEARCH ANALYST'S ANALYSIS:
    {analyst_analysis}

    CLAIM VERIFICATION REPORT:
    {claim_verification}

    CONTENT PLAN:
    {content_plan}

    GENERATED LINKEDIN POST:
    {generated_post}

    EVALUATION RUBRIC:

    1. RELEVANCE (1-10)
    - Does the post fulfil the user's original objective?
    - Does it stay focused on the intended topic?
    - Does it avoid unnecessary tangents?

    2. INSIGHT AND ORIGINALITY (1-10)
    - Does it provide meaningful insights rather than obvious statements?
    - Does it offer a useful perspective, interpretation or takeaway?
    - Avoid rewarding generic motivational statements or surface-level observations.

    3. STRUCTURE AND FLOW (1-10)
    - Is the post logically organized?
    - Does the hook lead naturally into the main content?
    - Does the post flow without repetition or unnecessary filler?

    4. AUDIENCE FIT (1-10)
    - Is the language appropriate for the intended audience?
    - Does the post provide value at the audience's expected knowledge level?
    - Does it avoid unnecessary jargon or oversimplification?

    ADDITIONAL QUALITATIVE EVALUATION:
    - Factual accuracy: assess claims using the research and verification report.
    - Plan alignment: assess adherence to the content plan and selected angle.
    - Hook quality: assess the effectiveness of the opening.
    - Readability: assess clarity and readability.
    - Authenticity: assess naturalness and avoid fabricated personal experiences.

    SCORING GUIDELINES:
    - 9-10: Exceptional. Strong, distinctive, valuable and polished.
    - 7-8: Good. Effective with only minor improvements needed.
    - 5-6: Average. Understandable but has meaningful weaknesses.
    - 3-4: Weak. Significant problems with quality or usefulness.
    - 1-2: Very poor. Fails to fulfil the objective.

    OVERALL SCORE:
    - Consider all four numeric scores when determining overall_score.
    - Do not inflate scores simply because the post is grammatically correct.
    - A post that is readable but generic should receive a low insight_score.
    - A post that does not serve its intended audience should receive a low audience_fit_score.
    - A strong hook cannot compensate for weak substance.

    DECISION RULES:
    - Approve only if the post meets a genuinely good quality standard.
    - Normally, approval should require an overall_score of at least 7.
    - Relevance, insight, structure and audience fit should generally each be at least 6.
    - If significant issues exist, mark it as needs_revision.
    - Do not approve a post simply because it is grammatically correct.
    - Be strict but constructive. Avoid nitpicking minor stylistic preferences.

    FACTUAL VERIFICATION RULES:
    - Use the Claim Verification Report as an important input.
    - Unsupported factual claims should normally result in needs_revision.
    - Partially supported claims should be examined carefully and revised if they overstate the evidence.
    - Do not treat an unsupported claim as necessarily false.
    - Do not approve a post merely because it sounds convincing.
    - Explain factual problems in weaknesses and provide actionable corrections.

    FEEDBACK RULES:
    - Identify the most important weaknesses, not every minor imperfection.
    - Provide specific, actionable improvement suggestions.
    - Do not recommend changes that would make the post generic or remove its useful insights.
    - Preserve the intended angle and objective while improving quality.
    """

    critique = critic_llm.invoke(prompt)

    return critique