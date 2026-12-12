from linkedin_ai_agent import document_research


def doc_source(number):
    return {"source_id": f"D{number}", "title": "doc", "content": "text"}


def web_source(number):
    return {"source_id": f"S{number}", "title": "web", "content": "text"}


def patch_pipeline(monkeypatch, outcome, relevant, web):
    calls = {"queries": []}

    monkeypatch.setattr(
        document_research,
        "retrieve_document_sources",
        lambda document_id, query: [doc_source(1), doc_source(2)]
    )
    monkeypatch.setattr(
        document_research,
        "grade_sources",
        lambda instruction, sources: {
            "outcome": outcome,
            "relevant_sources": relevant,
            "grades": [],
        }
    )

    def fake_search(query):
        calls["queries"].append(query)
        return web

    monkeypatch.setattr(document_research, "search_web", fake_search)

    return calls


def ids(result):
    return [source["source_id"] for source in result["research_results"]]


def test_correct_outcome_uses_only_the_document(monkeypatch):
    calls = patch_pipeline(
        monkeypatch, "correct", [doc_source(1)], [web_source(1)]
    )

    result = document_research.gather_document_research("doc-1", "topic")

    assert ids(result) == ["D1"]
    assert result["retrieval_outcome"] == "correct"
    assert calls["queries"] == []


def test_ambiguous_outcome_adds_web_results(monkeypatch):
    calls = patch_pipeline(
        monkeypatch, "ambiguous", [doc_source(1)], [web_source(1), web_source(2)]
    )

    result = document_research.gather_document_research("doc-1", "topic")

    assert ids(result) == ["D1", "S1", "S2"]
    assert result["retrieval_outcome"] == "ambiguous"
    assert calls["queries"] == ["topic"]


def test_incorrect_outcome_falls_back_to_the_web_only(monkeypatch):
    calls = patch_pipeline(
        monkeypatch, "incorrect", [], [web_source(1)]
    )

    result = document_research.gather_document_research("doc-1", "topic")

    assert ids(result) == ["S1"]
    assert result["retrieval_outcome"] == "incorrect"
    assert calls["queries"] == ["topic"]


def test_nothing_found_anywhere_gives_empty_results(monkeypatch):
    patch_pipeline(monkeypatch, "incorrect", [], [])

    result = document_research.gather_document_research("doc-1", "topic")

    assert result["research_results"] == []