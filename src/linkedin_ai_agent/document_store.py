import os
import uuid

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_URI = os.getenv("DB_URI")

if not DB_URI:
    raise RuntimeError("DB_URI is missing from your .env file.")

EMBEDDING_DIMENSIONS = 3072


def initialize_document_store():
    """Create the tables that hold uploaded documents and their chunks."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                chunk_count INTEGER NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id BIGSERIAL PRIMARY KEY,
                document_id TEXT NOT NULL
                    REFERENCES documents (document_id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL,
                page INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding vector({EMBEDDING_DIMENSIONS}) NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS document_chunks_document_id_idx
            ON document_chunks (document_id)
        """)


def save_document(
    filename: str,
    chunks: list[dict],
    embeddings: list[list[float]],
) -> str:
    """Store a document and its embedded chunks. Returns the new document_id."""

    if len(chunks) != len(embeddings):
        raise ValueError("Every chunk needs exactly one embedding.")

    document_id = uuid.uuid4().hex

    with psycopg.connect(DB_URI) as conn:
        conn.execute(
            """
            INSERT INTO documents (document_id, filename, chunk_count)
            VALUES (%s, %s, %s)
            """,
            (document_id, filename, len(chunks)),
        )

        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO document_chunks
                    (document_id, chunk_index, page, content, embedding)
                VALUES (%s, %s, %s, %s, %s::vector)
                """,
                [
                    (
                        document_id,
                        chunk["chunk_index"],
                        chunk["page"],
                        chunk["content"],
                        str(embedding),
                    )
                    for chunk, embedding in zip(chunks, embeddings)
                ],
            )

    return document_id


def search_chunks(
    document_id: str,
    query_embedding: list[float],
    limit: int = 6,
) -> list[dict]:
    """Return the chunks of one document closest to the query (cosine distance)."""

    with psycopg.connect(DB_URI) as conn:
        rows = conn.execute(
            """
            SELECT c.chunk_index, c.page, c.content, d.filename,
                   c.embedding <=> %s::vector AS distance
            FROM document_chunks c
            JOIN documents d ON d.document_id = c.document_id
            WHERE c.document_id = %s
            ORDER BY distance
            LIMIT %s
            """,
            (str(query_embedding), document_id, limit),
        ).fetchall()

    return [
        {
            "chunk_index": row[0],
            "page": row[1],
            "content": row[2],
            "filename": row[3],
            "distance": float(row[4]),
        }
        for row in rows
    ]


def get_document(document_id: str) -> dict | None:
    """Return basic information about a stored document, or None."""

    with psycopg.connect(DB_URI) as conn:
        row = conn.execute(
            """
            SELECT document_id, filename, chunk_count
            FROM documents
            WHERE document_id = %s
            """,
            (document_id,),
        ).fetchone()

    if row is None:
        return None

    return {"document_id": row[0], "filename": row[1], "chunk_count": row[2]}


def delete_document(document_id: str):
    """Delete a document and, through the cascade, all of its chunks."""

    with psycopg.connect(DB_URI) as conn:
        conn.execute(
            "DELETE FROM documents WHERE document_id = %s",
            (document_id,),
        )