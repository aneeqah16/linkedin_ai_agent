import pytest

from linkedin_ai_agent import retrieval


def fake_search(document_id, query_embedding, limit):
    return [
        {
            "chunk_index": 4,
            "page": 2,
            "content": "First chunk text",
            "filename": "report.pdf",
            "distance": 0.2,
        },
        {
            "chunk_index": 1,
            "page": 1,
            "content": "Second chunk text",
            "filename": "report.pdf",
            "distance": 0.4,
        },
    ]


def test_chunks_become_sources_in_the_web_result_shape(monkeypatch):
    monkeypatch.setattr(retrieval, "embed_query", lambda text: [0.0])
    monkeypatch.setattr(retrieval, "search_chunks", fake_search)

    sources = retrieval.retrieve_document_sources("doc-1", "key findings")

    assert [source["source_id"] for source in sources] == ["D1", "D2"]

    first = sources[0]

    assert first["title"] == "report.pdf (page 2)"
    assert first["url"] == "document://doc-1#page=2"
    assert first["content"] == "First chunk text"
    assert first["score"] == pytest.approx(0.8)
    assert first["origin"] == "document"

    web_result_keys = {
        "source_id", "title", "url", "content",
        "score", "published_date", "retrieved_at",
    }

    assert web_result_keys <= set(first)


def test_no_matching_chunks_gives_an_empty_list(monkeypatch):
    monkeypatch.setattr(retrieval, "embed_query", lambda text: [0.0])
    monkeypatch.setattr(
        retrieval,
        "search_chunks",
        lambda document_id, query_embedding, limit: []
    )

    assert retrieval.retrieve_document_sources("missing", "anything") == []


def test_query_and_limit_are_passed_through(monkeypatch):
    seen = {}

    def spy_embed(text):
        seen["query"] = text
        return [0.5]

    def spy_search(document_id, query_embedding, limit):
        seen["document_id"] = document_id
        seen["embedding"] = query_embedding
        seen["limit"] = limit
        return []

    monkeypatch.setattr(retrieval, "embed_query", spy_embed)
    monkeypatch.setattr(retrieval, "search_chunks", spy_search)

    retrieval.retrieve_document_sources("doc-9", "my question", limit=3)

    assert seen == {
        "query": "my question",
        "document_id": "doc-9",
        "embedding": [0.5],
        "limit": 3,
    }