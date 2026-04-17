from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.llm import BudgetCreate, BudgetRead, BudgetStatus
from app.services.budget_service import create_budget, check_budgets, list_budgets

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.post("/", response_model=BudgetRead, status_code=201)
async def create_budget_endpoint(data: BudgetCreate, db: AsyncSession = Depends(get_db)):
    return await create_budget(data, db)


@router.get("/", response_model=list[BudgetRead])
async def list_budgets_endpoint(
    month: int = Query(default=date.today().month, ge=1, le=12),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
):
    return await list_budgets(month, year, db)


@router.get("/check", response_model=list[BudgetStatus])
async def check_budgets_endpoint(
    month: int = Query(default=date.today().month, ge=1, le=12),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
):
    return await check_budgets(month, year, db)
