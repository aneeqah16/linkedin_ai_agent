import pytest

from linkedin_ai_agent.documents import (
    MAX_FILE_BYTES,
    UnsupportedDocument,
    extract_pages,
    split_into_chunks,
)


def test_text_file_is_read_as_one_page():
    pages = extract_pages("notes.txt", b"Hello world")

    assert pages == [(1, "Hello world")]


def test_unsupported_file_type_is_rejected():
    with pytest.raises(UnsupportedDocument):
        extract_pages("program.exe", b"data")


def test_oversized_file_is_rejected():
    with pytest.raises(UnsupportedDocument):
        extract_pages("big.txt", b"a" * (MAX_FILE_BYTES + 1))


def test_empty_file_is_rejected():
    with pytest.raises(UnsupportedDocument):
        extract_pages("empty.txt", b"   ")


def test_unreadable_pdf_is_rejected():
    with pytest.raises(UnsupportedDocument):
        extract_pages("broken.pdf", b"this is not a real pdf")


def test_chunks_keep_page_numbers_and_stay_small():
    long_text = "word " * 600
    chunks = split_into_chunks([(1, long_text), (2, "short second page")])

    assert len(chunks) > 2
    assert {chunk["page"] for chunk in chunks} == {1, 2}
    assert [chunk["chunk_index"] for chunk in chunks] == list(range(len(chunks)))
    assert max(len(chunk["content"]) for chunk in chunks) <= 1000