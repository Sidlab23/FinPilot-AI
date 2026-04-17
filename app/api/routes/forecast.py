from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.llm import ForecastResult
from app.ml.forecaster import forecast_monthly_spend

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("/monthly", response_model=list[ForecastResult])
async def monthly_forecast(db: AsyncSession = Depends(get_db)):
    """
    Forecast next N months of spending.
    Uses XGBoost when sufficient data exists, otherwise weighted moving average.
    """
    return await forecast_monthly_spend(db)
