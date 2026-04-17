from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.llm import AnomalyResult
from app.ml.anomaly_detector import run_anomaly_detection

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("/run", response_model=list[AnomalyResult])
async def detect_anomalies(db: AsyncSession = Depends(get_db)):
    """
    Run Isolation Forest anomaly detection over all expense transactions.
    Returns only the flagged anomalies.
    """
    return await run_anomaly_detection(db)
