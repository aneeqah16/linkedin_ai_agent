from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


def analyze_research(query: str, research_results: list[dict]):

    research = "\n\n".join(
        [
            f"Title: {result['title']}\n"
            f"URL: {result['url']}\n"
            f"Content: {result['content']}"
            for result in research_results
        ]
    )

    prompt = f"""
    You are an AI research analyst assisting with LinkedIn content creation.

    Topic: {query}

    Analyse the following research material:

    {research}

    Your task:
    1. Identify the most important insights.
    2. Identify emerging trends or patterns.
    3. Highlight interesting facts or claims.
    4. Suggest 3 interesting LinkedIn content angles.

    Do not invent facts. Base your analysis only on the provided research.
    Clearly distinguish reported claims from your own interpretation.
    """

    response = llm.invoke(prompt)

    analysis = "".join(
        block["text"]
        for block in response.content
        if block["type"] == "text"
    )

    return analysis