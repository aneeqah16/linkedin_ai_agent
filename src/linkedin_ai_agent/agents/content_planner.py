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

    Research Analyst's analysis:
    {analyst_analysis}

    Research sources:
    {research}

    Create a strategic plan for a LinkedIn post.

    Instructions:
    1. Select the most compelling content angle.
    2. Define the primary objective of the post.
    3. Identify the target audience.
    4. Select 3-5 key points to cover.
    5. Create a logical post structure.
    6. Suggest a direction for the opening hook.
    7. Suggest an appropriate call to action.

    Do not invent facts or introduce unsupported claims.
    Avoid generic or overly promotional content.
    The plan should support an authentic, informative LinkedIn post.

    Return the result using the defined structured output.
    """

    plan = planner_llm.invoke(prompt)

    return plan