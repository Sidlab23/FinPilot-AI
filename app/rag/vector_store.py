"""ChromaDB vector store wrapper for local RAG."""
from functools import lru_cache
from app.core.config import get_settings

settings = get_settings()
COLLECTION_NAME = "finpilot_docs"


@lru_cache(maxsize=1)
def get_chroma_client():
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
    except ImportError:
        raise RuntimeError("chromadb not installed. Run: pip install chromadb")
    return chromadb.PersistentClient(
        path=settings.chroma_persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_documents(chunks: list[str], embeddings: list[list[float]], doc_id: str) -> None:
    collection = get_collection()
    ids = [f"{doc_id}__chunk_{i}" for i in range(len(chunks))]
    collection.add(documents=chunks, embeddings=embeddings, ids=ids)


def query_similar(embedding: list[float], n_results: int = 5) -> list[dict]:
    collection = get_collection()
    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(n_results, collection.count() or 1),
        include=["documents", "distances"],
    )
    docs = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]
    return [{"text": doc, "distance": dist} for doc, dist in zip(docs, distances)]
