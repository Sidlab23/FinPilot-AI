from datetime import date
from typing import Optional, Sequence
from sqlalchemy import select, func, extract, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate, TransactionUpdate


class TransactionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, data: TransactionCreate, **extra) -> Transaction:
        tx = Transaction(**data.model_dump(), **extra)
        self.db.add(tx)
        await self.db.commit()
        await self.db.refresh(tx)
        return tx

    async def get_by_id(self, tx_id: int) -> Optional[Transaction]:
        result = await self.db.execute(select(Transaction).where(Transaction.id == tx_id))
        return result.scalar_one_or_none()

    async def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
        category: Optional[str] = None,
        type_filter: Optional[str] = None,
    ) -> Sequence[Transaction]:
        stmt = select(Transaction).order_by(Transaction.transaction_date.desc())
        if category:
            stmt = stmt.where(Transaction.category == category)
        if type_filter:
            stmt = stmt.where(Transaction.type == type_filter)
        stmt = stmt.limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def update(self, tx_id: int, data: TransactionUpdate) -> Optional[Transaction]:
        tx = await self.get_by_id(tx_id)
        if not tx:
            return None
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(tx, field, value)
        await self.db.commit()
        await self.db.refresh(tx)
        return tx

    async def delete(self, tx_id: int) -> bool:
        tx = await self.get_by_id(tx_id)
        if not tx:
            return False
        await self.db.delete(tx)
        await self.db.commit()
        return True

    async def get_by_month(self, month: int, year: int) -> Sequence[Transaction]:
        stmt = select(Transaction).where(
            and_(
                extract("month", Transaction.transaction_date) == month,
                extract("year", Transaction.transaction_date) == year,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def monthly_totals_by_type(self, month: int, year: int) -> dict:
        stmt = (
            select(Transaction.type, func.sum(Transaction.amount))
            .where(
                and_(
                    extract("month", Transaction.transaction_date) == month,
                    extract("year", Transaction.transaction_date) == year,
                )
            )
            .group_by(Transaction.type)
        )
        result = await self.db.execute(stmt)
        return {row[0]: float(row[1]) for row in result.all()}

    async def category_breakdown(self, month: int, year: int) -> list[dict]:
        stmt = (
            select(Transaction.category, func.sum(Transaction.amount), func.count(Transaction.id))
            .where(
                and_(
                    Transaction.type == "expense",
                    extract("month", Transaction.transaction_date) == month,
                    extract("year", Transaction.transaction_date) == year,
                )
            )
            .group_by(Transaction.category)
            .order_by(func.sum(Transaction.amount).desc())
        )
        result = await self.db.execute(stmt)
        rows = result.all()
        total = sum(float(r[1]) for r in rows)
        return [
            {
                "category": r[0] or "Uncategorized",
                "total": float(r[1]),
                "count": r[2],
                "percent_of_spend": round((float(r[1]) / total * 100) if total else 0, 2),
            }
            for r in rows
        ]

    async def get_all_for_anomaly(self) -> Sequence[Transaction]:
        """Fetch all expense transactions for ML processing."""
        stmt = select(Transaction).where(Transaction.type == "expense").order_by(Transaction.transaction_date)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_monthly_expense_totals(self) -> list[dict]:
        """Returns monthly expense totals for forecasting."""
        stmt = (
            select(
                extract("year", Transaction.transaction_date).label("year"),
                extract("month", Transaction.transaction_date).label("month"),
                func.sum(Transaction.amount).label("total"),
            )
            .where(Transaction.type == "expense")
            .group_by("year", "month")
            .order_by("year", "month")
        )
        result = await self.db.execute(stmt)
        return [{"year": int(r.year), "month": int(r.month), "total": float(r.total)} for r in result.all()]

    async def get_category_spend(self, category: str, month: int, year: int) -> float:
        stmt = select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
            and_(
                Transaction.type == "expense",
                Transaction.category == category,
                extract("month", Transaction.transaction_date) == month,
                extract("year", Transaction.transaction_date) == year,
            )
        )
        result = await self.db.execute(stmt)
        return float(result.scalar())
