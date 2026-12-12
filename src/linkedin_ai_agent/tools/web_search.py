
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

tavily_client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)


def search_web(query: str):

    response = tavily_client.search(
        query=query,
        max_results=5,
    )

    results = response.get("results", [])

    research_data = []

    retrieved_at = datetime.now(timezone.utc).isoformat()

    for index, result in enumerate(results, start=1):

        research_data.append(
            {
                "source_id": f"S{index}",
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "content": result.get("content", ""),
                "score": result.get("score"),
                "published_date": result.get("published_date"),
                "retrieved_at": retrieved_at,
            }
        )

    return research_data
