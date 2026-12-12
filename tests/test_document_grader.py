import pytest

from linkedin_ai_agent.agents import document_grader
from linkedin_ai_agent.agents.document_grader import ChunkGrade, RetrievalGrades


def make_sources(count):
    return [
        {"source_id": f"D{n}", "title": "doc", "content": f"text {n}"}
        for n in range(1, count + 1)
    ]


@pytest.mark.parametrize("total, relevant, expected", [
    (0, 0, "incorrect"),
    (6, 0, "incorrect"),
    (6, 1, "ambiguous"),
    (6, 2, "ambiguous"),
    (6, 3, "correct"),
    (6, 6, "correct"),
    (4, 1, "ambiguous"),
    (4, 2, "correct"),
    (2, 1, "correct"),
    (1, 1, "correct"),
])
def test_outcome_depends_on_share_of_relevant_chunks(total, relevant, expected):
    assert document_grader.decide_outcome(total, relevant) == expected


def test_only_relevant_sources_are_kept(monkeypatch):
    monkeypatch.setattr(
        document_grader,
        "grade_chunks",
        lambda instruction, sources: RetrievalGrades(grades=[
            ChunkGrade(source_id="D1", relevant=True, reason="on topic"),
            ChunkGrade(source_id="D2", relevant=False, reason="off topic"),
            ChunkGrade(source_id="D3", relevant=True, reason="on topic"),
        ])
    )

    result = document_grader.grade_sources("write about the topic", make_sources(3))

    assert [s["source_id"] for s in result["relevant_sources"]] == ["D1", "D3"]
    assert result["outcome"] == "correct"
    assert len(result["grades"]) == 3


def test_invented_and_missing_grades_are_ignored(monkeypatch):
    monkeypatch.setattr(
        document_grader,
        "grade_chunks",
        lambda instruction, sources: RetrievalGrades(grades=[
            ChunkGrade(source_id="D1", relevant=True, reason="on topic"),
            ChunkGrade(source_id="D9", relevant=True, reason="invented id"),
        ])
    )

    result = document_grader.grade_sources("write about the topic", make_sources(3))

    assert [s["source_id"] for s in result["relevant_sources"]] == ["D1"]
    assert [g["source_id"] for g in result["grades"]] == ["D1"]
    assert result["outcome"] == "ambiguous"


def test_no_sources_skips_the_llm(monkeypatch):
    monkeypatch.setattr(
        document_grader,
        "grade_chunks",
        lambda *args: pytest.fail("The LLM should not be called without sources.")
    )

    result = document_grader.grade_sources("anything", [])

    assert result == {"outcome": "incorrect", "relevant_sources": [], "grades": []}