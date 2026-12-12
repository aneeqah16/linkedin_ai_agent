from .source_formatting import wrap_sources

from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


def analyze_research(query: str, research_results: list[dict]):

    research = "\n\n".join(
        [
            f"""
            Source ID: {result['source_id']}
            Title: {result['title']}
            URL: {result['url']}
            Published date: {result.get('published_date') or 'Not provided'}
            Retrieved at: {result['retrieved_at']}
            Search relevance score: {result.get('score')}
            Content: {result['content']}
            """
            for result in research_results
        ]
    )

    prompt = f"""
    You are an AI research analyst assisting with LinkedIn content creation.

    Topic: {query}

    Analyse the following research material:

    {wrap_sources(research)}

    Your tasks:

    1. Identify the most important insights.
    2. Identify emerging trends or patterns.
    3. Highlight interesting facts and claims.
    4. Suggest 3 interesting LinkedIn content angles.
    5. Identify claims that are supported by multiple sources.
    6. Identify claims that are supported by only one source.
    7. Highlight missing publication dates or potentially outdated information.

    IMPORTANT SOURCE RULES:

    - Use only the provided research material.
    - Do not invent facts, statistics, dates, or sources.
    - Attach source IDs such as [S1] or [S2] to factual claims.
    - Cite the relevant source IDs immediately after each claim.
    - If a claim cannot be supported by the provided material,
      explicitly say so.
    - Do not treat Tavily's relevance score as a measure of credibility.
    - Clearly distinguish reported facts from your own interpretation.

    Organize your response using these headings:

    1. Key Insights
    2. Emerging Trends
    3. Important Claims and Evidence
    4. Multiple-Source Support
    5. Research Limitations
    6. Suggested LinkedIn Content Angles
    """

    response = llm.invoke(prompt)

    if isinstance(response.content, str):
        return response.content

    analysis = "".join(
        block["text"]
        for block in response.content
        if block.get("type") == "text"
    )

    return analysis
