from fastapi.testclient import TestClient

import api


def test_upload_returns_document_info(monkeypatch):
    monkeypatch.setattr(
        api,
        "ingest_document",
        lambda filename, data: {
            "document_id": "abc",
            "filename": filename,
            "chunk_count": 2,
            "page_count": 1,
        }
    )

    client = TestClient(api.app)

    response = client.post(
        "/documents",
        files={"file": ("notes.txt", b"hello", "text/plain")}
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == "abc"


def test_upload_rejects_unsupported_file_type():
    client = TestClient(api.app)

    response = client.post(
        "/documents",
        files={"file": ("virus.exe", b"data", "application/octet-stream")}
    )

    assert response.status_code == 400