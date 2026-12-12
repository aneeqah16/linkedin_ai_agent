import pytest

from linkedin_ai_agent.document_store import (
    EMBEDDING_DIMENSIONS,
    delete_document,
    get_document,
    initialize_document_store,
    save_document,
    search_chunks,
)


def unit_vector(position: int) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[position] = 1.0
    return vector


def test_search_returns_the_closest_chunk_first():
    initialize_document_store()

    chunks = [
        {"chunk_index": 0, "page": 1, "content": "About cats"},
        {"chunk_index": 1, "page": 1, "content": "About dogs"},
        {"chunk_index": 2, "page": 2, "content": "About birds"},
    ]
    embeddings = [unit_vector(0), unit_vector(1), unit_vector(2)]

    document_id = save_document("pets.txt", chunks, embeddings)

    try:
        document = get_document(document_id)
        assert document["filename"] == "pets.txt"
        assert document["chunk_count"] == 3

        results = search_chunks(document_id, unit_vector(1), limit=2)

        assert len(results) == 2
        assert results[0]["content"] == "About dogs"
        assert results[0]["page"] == 1
        assert results[0]["distance"] < results[1]["distance"]

    finally:
        delete_document(document_id)

    assert get_document(document_id) is None


def test_search_only_returns_chunks_from_the_requested_document():
    initialize_document_store()

    first_id = save_document(
        "a.txt",
        [{"chunk_index": 0, "page": 1, "content": "from a"}],
        [unit_vector(0)],
    )
    second_id = save_document(
        "b.txt",
        [{"chunk_index": 0, "page": 1, "content": "from b"}],
        [unit_vector(0)],
    )

    try:
        results = search_chunks(first_id, unit_vector(0))

        assert [result["content"] for result in results] == ["from a"]

    finally:
        delete_document(first_id)
        delete_document(second_id)


def test_save_document_rejects_mismatched_embeddings():
    initialize_document_store()

    with pytest.raises(ValueError):
        save_document(
            "bad.txt",
            [{"chunk_index": 0, "page": 1, "content": "text"}],
            [],
        )
        