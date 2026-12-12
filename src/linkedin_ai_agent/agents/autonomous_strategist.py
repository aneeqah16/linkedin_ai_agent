from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()


class ContentStrategy(BaseModel):

    content_theme: str = Field(
        description="The broader subject area the LinkedIn post will focus on."
    )

    target_audience: str = Field(
        description="The specific audience the post is intended to reach."
    )

    content_angle: str = Field(
        description="The unique perspective, argument, insight, or hook of the post."
    )

    content_format: str = Field(
        description="The format best suited for the post, such as a technical breakdown, "
                    "opinion, case study, comparison, lessons learned, or tutorial."
    )

    content_direction: str = Field(
        description="A detailed editorial direction combining the theme, audience, "
                    "angle and format into a coherent writing strategy."
    )

    research_query: str = Field(
        description="A focused web search query to gather information supporting the chosen angle."
    )


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

structured_llm = llm.with_structured_output(ContentStrategy)


def create_content_strategy(user_input: str) -> ContentStrategy:

    prompt = f"""
    You are an autonomous LinkedIn content strategist responsible
    for making deliberate editorial decisions.

    User objective:
    {user_input}

    Your responsibilities:

    1. CONTENT THEME:
    Identify the core subject the content should focus on.

    2. TARGET AUDIENCE:
    Identify the people who would find this content valuable.
    Be specific rather than choosing a broad audience.

    3. CONTENT ANGLE:
    Choose a distinctive perspective, insight, problem,
    argument, lesson or opportunity.
    Avoid generic summaries of a topic.

    4. CONTENT FORMAT:
    Choose the most suitable format, such as:
    - Technical breakdown
    - Practical tutorial
    - Industry analysis
    - Opinion or perspective
    - Case study
    - Lessons learned
    - Myth vs reality
    - Comparison

    5. CONTENT DIRECTION:
    Combine the theme, audience, angle and format into
    a clear editorial brief.
    Explain what the post should communicate and what
    makes it worth reading.
    Avoid generic motivational content and clickbait.

    6. RESEARCH QUERY:
    Create a focused search query that will help gather
    credible, relevant information for the selected angle.
    Prefer specific questions, developments, evidence or
    technical details over broad searches.

    STRATEGIC RULES:

    - Preserve the user's original objective.
    - Don't invent a topic unrelated to the user's objective.
    - Avoid repetitive or generic LinkedIn content.
    - Prefer actionable insights, depth and originality.
    - Ensure the research query supports the chosen angle.
    - Make all strategic decisions consistent with each other.

    Return the result in the required structured format.
    """
    return structured_llm.invoke(prompt)