from io import BytesIO
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

MAX_FILE_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


class UnsupportedDocument(Exception):
    """The uploaded file cannot be used (wrong type, too large, or unreadable)."""


def extract_pages(filename: str, data: bytes) -> list[tuple[int, str]]:
    """Return (page_number, text) pairs from an uploaded file."""

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedDocument("Only PDF, TXT and MD files are supported.")

    if len(data) > MAX_FILE_BYTES:
        raise UnsupportedDocument("File is too large (limit is 10 MB).")

    if extension == ".pdf":
        try:
            reader = PdfReader(BytesIO(data))
            pages = [
                (number, page.extract_text() or "")
                for number, page in enumerate(reader.pages, start=1)
            ]
        except Exception:
            raise UnsupportedDocument("Could not read this PDF.")
    else:
        pages = [(1, data.decode("utf-8", errors="replace"))]

    pages = [(number, text) for number, text in pages if text.strip()]

    if not pages:
        raise UnsupportedDocument("No readable text was found in this file.")

    return pages


def split_into_chunks(
    pages: list[tuple[int, str]],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Split page text into overlapping chunks that remember their page."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    chunks = []

    for page_number, text in pages:
        for piece in splitter.split_text(text):
            chunks.append({
                "chunk_index": len(chunks),
                "page": page_number,
                "content": piece,
            })

    return chunks