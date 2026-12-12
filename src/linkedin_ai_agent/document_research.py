from .agents.document_grader import grade_sources
from .retrieval import retrieve_document_sources
from .tools.web_search import search_web


def gather_document_research(document_id: str, instruction: str) -> dict:
    """Corrective retrieval: use the document when it helps, the web when it doesn't."""

    sources = retrieve_document_sources(document_id, instruction)
    grading = grade_sources(instruction, sources)

    outcome = grading["outcome"]
    document_sources = grading["relevant_sources"]

    web_sources = []

    if outcome != "correct":
        web_sources = search_web(instruction)

    return {
        "research_results": document_sources + web_sources,
        "retrieval_outcome": outcome,
        "retrieval_grades": grading["grades"],
    }