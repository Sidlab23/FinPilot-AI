from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.llm import RAGAnswer
from app.rag.rag_service import ingest_document, query_documents

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {"application/pdf", "text/plain"}


@router.post("/upload", status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a PDF or text document for RAG indexing."""
    if file.content_type not in ALLOWED_TYPES and not (
        file.filename and (file.filename.endswith(".pdf") or file.filename.endswith(".txt"))
    ):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")

    content = await file.read()
    doc = await ingest_document(
        filename=file.filename or "unknown",
        content=content,
        file_type=file.content_type or "text/plain",
        db=db,
    )
    return {"id": doc.id, "filename": doc.filename, "chunks": doc.chunk_count}


@router.post("/query", response_model=RAGAnswer)
async def query_document(payload: dict):
    """Query indexed documents using retrieval-grounded generation."""
    question = payload.get("question", "")
    if not question:
        raise HTTPException(status_code=400, detail="'question' field is required")
    return await query_documents(question)
