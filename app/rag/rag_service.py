"""RAG pipeline: ingest documents, query with retrieval-grounded generation."""
import io
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.rag.chunker import chunk_text
from app.rag.embedder import embed_texts, embed_query
from app.rag.vector_store import add_documents, query_similar
from app.repositories.transaction_repo import TransactionRepository
from app.models.document import Document
from app.clients.ollama_client import get_ollama_client
from app.schemas.llm import RAGAnswer
from app.core.logging import get_logger

logger = get_logger(__name__)

_RAG_SYSTEM = (
    "You are a financial assistant answering questions based on the provided document excerpts. "
    "Only use information from the context below. If the answer is not in the context, say so clearly."
)


async def ingest_document(
    filename: str,
    content: bytes,
    file_type: str,
    db: AsyncSession,
) -> Document:
    text = _extract_text(content, file_type, filename)
    chunks = chunk_text(text)
    embeddings = embed_texts(chunks)

    doc = Document(
        filename=filename,
        file_type=file_type,
        content_preview=text[:500],
        chunk_count=len(chunks),
        indexed=True,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    add_documents(chunks, embeddings, doc_id=str(doc.id))
    logger.info("document_ingested", filename=filename, chunks=len(chunks))
    return doc


async def query_documents(question: str) -> RAGAnswer:
    q_embedding = embed_query(question)
    retrieved = query_similar(q_embedding, n_results=5)

    if not retrieved:
        return RAGAnswer(
            question=question,
            answer="No documents have been uploaded yet.",
            sources=[],
            grounded=False,
        )

    context = "\n\n---\n\n".join(r["text"] for r in retrieved)
    prompt = f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer:"

    client = get_ollama_client()
    answer = await client.generate(prompt=prompt, system=_RAG_SYSTEM)

    sources = [r["text"][:120] + "..." for r in retrieved[:3]]
    grounded = any(
        word.lower() in answer.lower()
        for r in retrieved
        for word in r["text"].split()[:10]
    )

    return RAGAnswer(question=question, answer=answer, sources=sources, grounded=grounded)


def _extract_text(content: bytes, file_type: str, filename: str) -> str:
    if file_type == "application/pdf" or filename.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            logger.warning("pdf_extraction_failed", error=str(e))
            return content.decode("utf-8", errors="ignore")
    return content.decode("utf-8", errors="ignore")
