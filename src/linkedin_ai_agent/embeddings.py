from langchain_google_genai import GoogleGenerativeAIEmbeddings

EMBEDDING_MODEL = "models/gemini-embedding-001"

_embeddings = None


def _get_embeddings():
    global _embeddings

    if _embeddings is None:
        _embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)

    return _embeddings


def embed_documents(texts: list[str]) -> list[list[float]]:
    return _get_embeddings().embed_documents(texts)


def embed_query(text: str) -> list[float]:
    return _get_embeddings().embed_query(text)