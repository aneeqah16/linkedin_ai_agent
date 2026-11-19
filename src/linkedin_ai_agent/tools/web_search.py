import os

from dotenv import load_dotenv
from tavily import TavilyClient


load_dotenv()

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_web(query: str):

    response = tavily_client.search(
        query=query,
        max_results=2,
    )

    results = response["results"]

    research_data = []

    for result in results:
        research_data.append(
            {
                "title": result["title"],
                "url": result["url"],
                "content": result["content"],
                "score": result["score"],
            }
        )

    return research_data