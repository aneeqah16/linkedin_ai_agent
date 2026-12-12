from .source_formatting import wrap_sources

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")


def write_post(
    query: str,
    content_plan: dict,
    analyst_analysis: str,
    research_results: list[dict],
    previous_post: str = "",
    critique: dict = None,
    human_feedback: str = "",
    content_direction: str = "",
    target_audience: str = "",
    content_angle: str = "",
    content_format: str = ""
):

    research = "\n\n".join([
        f"Title: {result['title']}\n"
        f"URL: {result['url']}\n"
        f"Content: {result['content']}"
        for result in research_results
    ])

    revision_instructions = ""

    if previous_post and (critique or human_feedback):

        revision_instructions = f"""
        REVISION MODE:

        PREVIOUS POST:
        {previous_post}

        CRITIC FEEDBACK:
        {critique if critique else "No additional critic feedback."}

        HUMAN FEEDBACK:
        {human_feedback if human_feedback else "No additional human feedback."}

        Your task is to revise the previous post.

        Instructions:
        - Address the critic's identified weaknesses.
        - Follow the human's requested changes carefully.
        - Prioritize human instructions if they conflict with
          the critic's suggestions.
        - Preserve the original content angle and objective
          unless the human requests a change.
        - Maintain factual grounding in the provided research.
        - Do not introduce unsupported claims.
        - Do not blindly rewrite parts that are already effective.
        - Return only the revised LinkedIn post.
        """

    prompt = f"""
    You are an expert LinkedIn content writer.

    Your task is to write a high-quality LinkedIn post based on
    the provided research, strategic decisions and content plan.

    ORIGINAL USER QUERY:
    {query}

    CONTENT DIRECTION:
    {content_direction if content_direction else "Follow the content direction defined in the content plan."}

    TARGET AUDIENCE:
    {target_audience if target_audience else "Follow the target audience defined in the content plan."}

    STRATEGIC CONTENT ANGLE:
    {content_angle if content_angle else "Follow the selected angle defined in the content plan."}

    PREFERRED CONTENT FORMAT:
    {content_format if content_format else "Follow the structure defined in the content plan."}

    RESEARCH RESULTS:
    {wrap_sources(research)}

    RESEARCH ANALYST'S ANALYSIS:
    {analyst_analysis}

    CONTENT PLAN:
    {content_plan}

    Writing instructions:
    - Follow the selected content angle and objective.
    - Write specifically for the intended target audience.
    - Use the preferred content format appropriately.
    - Follow the suggested post structure.
    - Use an engaging opening hook without clickbait.
    - Write in a conversational but professional tone.
    - Use short paragraphs for readability.
    - Avoid unsupported facts, statistics and claims.
    - Do not fabricate personal experiences.
    - Synthesize the research instead of merely summarizing it.
    - Avoid excessive emojis, hashtags and bullet points.
    - Avoid sounding promotional or robotic.
    - End with the suggested call to action.
    - Return only the LinkedIn post.

    {revision_instructions}
    """

    response = llm.invoke(prompt)

    if isinstance(response.content, str):
        return response.content

    return "\n".join(
        block["text"] for block in response.content
        if block.get("type") == "text"
    )
