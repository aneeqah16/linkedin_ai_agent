from datetime import datetime, timezone

from .document_store import search_chunks
from .embeddings import embed_query

DEFAULT_TOP_K = 6


def retrieve_document_sources(
    document_id: str,
    query: str,
    limit: int = DEFAULT_TOP_K,
) -> list[dict]:
    """Search one uploaded document and return chunks shaped like web results."""

    chunks = search_chunks(document_id, embed_query(query), limit=limit)

    retrieved_at = datetime.now(timezone.utc).isoformat()

    return [
        {
            "source_id": f"D{number}",
            "title": f"{chunk['filename']} (page {chunk['page']})",
            "url": f"document://{document_id}#page={chunk['page']}",
            "content": chunk["content"],
            "score": round(1 - chunk["distance"], 4),
            "published_date": None,
            "retrieved_at": retrieved_at,
            "origin": "document",
            "distance": chunk["distance"],
        }
        for number, chunk in enumerate(chunks, start=1)
    ]