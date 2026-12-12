from .source_formatting import wrap_sources
from pydantic import BaseModel, Field

from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv


load_dotenv()


class ContentPlan(BaseModel):

    selected_angle: str = Field(
        description="The chosen LinkedIn content angle"
    )

    post_objective: str = Field(
        description="The primary objective of the post"
    )

    target_audience: str = Field(
        description="The audience this post is intended for"
    )

    key_points: list[str] = Field(
        description="The main points the post should cover"
    )

    post_structure: list[str] = Field(
        description="The logical flow of the LinkedIn post"
    )

    hook_direction: str = Field(
        description="The direction for the opening hook"
    )

    call_to_action: str = Field(
        description="The suggested closing or call to action"
    )


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
)

planner_llm = llm.with_structured_output(ContentPlan)

def plan_content(
    query: str,
    analyst_analysis: str,
    research_results: list[dict],
    content_direction : str = "",
    target_audience: str = "",
    content_angle: str = "",
    content_format: str = ""
):

    research = "\n\n".join(
        [
            f"Title: {result['title']}\n"
            f"URL: {result['url']}\n"
            f"Content: {result['content']}"
            for result in research_results
        ]
    )

    prompt = f"""
    You are a strategic LinkedIn content planner.

    Original topic: {query}

    Strategist's content direction:
    {content_direction if content_direction else "Choose the most suitable angle based on the research and original topic."}

    Strategist's target audience:
    {target_audience if target_audience else "Determine the most appropriate audience."}

    Strategist's chosen angle:
    {content_angle if content_angle else "Choose the strongest angle based on the topic and research."}

    Strategist's preferred format:
    {content_format if content_format else "Choose the most suitable post format."}

    Research Analyst's analysis:
    {analyst_analysis}

    Research sources:
    {wrap_sources(research)}

    Create a strategic plan for a LinkedIn post.

    Instructions:
    1. Align the selected angle with the strategist's chosen angle.
    2. Define the primary objective of the post.
    3. Focus on the strategist's intended audience.
    4. Select 3-5 key points supported by research.
    5. Create a logical post structure appropriate for the chosen format.
    6. Suggest a hook that captures attention without clickbait.
    7. Suggest an appropriate call to action.
    8. Ensure the plan reflects the content direction and format.
    9. Do not invent facts or introduce unsupported claims.
    10. Avoid generic or overly promotional content.

    The post should be informative, authentic, engaging and relevant
    to its intended audience.

    Return the result using the defined structured output.
    """

    plan = planner_llm.invoke(prompt)

    return plan