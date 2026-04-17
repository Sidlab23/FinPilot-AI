from fastapi import APIRouter
from app.clients.ollama_client import get_ollama_client

router = APIRouter()


@router.get("/health")
async def health_check():
    ollama_ok = await get_ollama_client().health_check()
    return {
        "status": "ok",
        "ollama": "reachable" if ollama_ok else "unreachable",
    }
