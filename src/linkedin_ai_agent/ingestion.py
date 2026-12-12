from .document_store import save_document
from .documents import UnsupportedDocument, extract_pages, split_into_chunks
from .embeddings import embed_documents

MAX_CHUNKS = 300


def ingest_document(filename: str, data: bytes) -> dict:
    """Read, chunk, embed and store an uploaded file."""

    pages = extract_pages(filename, data)
    chunks = split_into_chunks(pages)

    if len(chunks) > MAX_CHUNKS:
        raise UnsupportedDocument(
            f"This document is too long ({len(chunks)} chunks, "
            f"the limit is {MAX_CHUNKS}). Try a shorter file."
        )

    embeddings = embed_documents([chunk["content"] for chunk in chunks])
    document_id = save_document(filename, chunks, embeddings)

    return {
        "document_id": document_id,
        "filename": filename,
        "chunk_count": len(chunks),
        "page_count": len(pages),
    }