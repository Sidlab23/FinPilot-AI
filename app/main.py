from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.base import init_db
from app.api.routes import health, transactions, reports, budgets, anomalies, forecast, documents

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("finpilot_starting", env=settings.app_env)
    await init_db()
    logger.info("database_initialized")
    yield
    logger.info("finpilot_shutting_down")


app = FastAPI(
    title="FinPilot AI",
    description="Local-first AI finance copilot powered by Ollama",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=str(request.url), error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(health.router, tags=["health"])
app.include_router(transactions.router)
app.include_router(reports.router)
app.include_router(budgets.router)
app.include_router(anomalies.router)
app.include_router(forecast.router)
app.include_router(documents.router)
