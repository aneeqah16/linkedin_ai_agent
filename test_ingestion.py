import pytest

from linkedin_ai_agent import ingestion
from linkedin_ai_agent.documents import UnsupportedDocument


def test_ingest_document_runs_the_whole_pipeline(monkeypatch):
    saved = {}

    monkeypatch.setattr(
        ingestion,
        "embed_documents",
        lambda texts: [[0.0] for _ in texts]
    )

    def fake_save(filename, chunks, embeddings):
        saved["filename"] = filename
        saved["chunks"] = len(chunks)
        saved["embeddings"] = len(embeddings)
        return "doc-1"

    monkeypatch.setattr(ingestion, "save_document", fake_save)

    result = ingestion.ingest_document("notes.txt", b"Some text worth storing.")

    assert result == {
        "document_id": "doc-1",
        "filename": "notes.txt",
        "chunk_count": 1,
        "page_count": 1,
    }
    assert saved["chunks"] == saved["embeddings"] == 1


def test_ingest_document_rejects_very_long_documents(monkeypatch):
    def must_not_embed(texts):
        pytest.fail("Embedding should not run for oversized documents.")

    monkeypatch.setattr(ingestion, "embed_documents", must_not_embed)

    paragraph = "sentence number one. " * 60 + "\n\n"
    long_text = paragraph * (ingestion.MAX_CHUNKS + 50)

    with pytest.raises(UnsupportedDocument):
        ingestion.ingest_document("long.txt", long_text.encode())