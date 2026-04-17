from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.llm import MonthlySummary, CategoryBreakdown
from app.services.analytics_service import get_monthly_summary, get_category_breakdown

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/monthly-summary", response_model=MonthlySummary)
async def monthly_summary(
    month: int = Query(default=date.today().month, ge=1, le=12),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
):
    return await get_monthly_summary(month, year, db)


@router.get("/category-breakdown", response_model=list[CategoryBreakdown])
async def category_breakdown(
    month: int = Query(default=date.today().month, ge=1, le=12),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
):
    return await get_category_breakdown(month, year, db)
