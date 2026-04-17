from typing import Optional, Sequence
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.budget import Budget
from app.schemas.llm import BudgetCreate


class BudgetRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_or_update(self, data: BudgetCreate) -> Budget:
        existing = await self.get_by_category_month(data.category, data.month, data.year)
        if existing:
            existing.monthly_limit = data.monthly_limit
            await self.db.commit()
            await self.db.refresh(existing)
            return existing

        budget = Budget(**data.model_dump())
        self.db.add(budget)
        await self.db.commit()
        await self.db.refresh(budget)
        return budget

    async def get_by_category_month(self, category: str, month: int, year: int) -> Optional[Budget]:
        stmt = select(Budget).where(
            and_(Budget.category == category, Budget.month == month, Budget.year == year)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_month(self, month: int, year: int) -> Sequence[Budget]:
        stmt = select(Budget).where(and_(Budget.month == month, Budget.year == year))
        result = await self.db.execute(stmt)
        return result.scalars().all()
