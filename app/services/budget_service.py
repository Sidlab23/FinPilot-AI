from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.budget_repo import BudgetRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import BudgetCreate, BudgetRead, BudgetStatus


async def create_budget(data: BudgetCreate, db: AsyncSession) -> BudgetRead:
    repo = BudgetRepository(db)
    budget = await repo.create_or_update(data)
    return BudgetRead.model_validate(budget)


async def check_budgets(month: int, year: int, db: AsyncSession) -> list[BudgetStatus]:
    budget_repo = BudgetRepository(db)
    tx_repo = TransactionRepository(db)

    budgets = await budget_repo.list_by_month(month, year)
    results: list[BudgetStatus] = []

    for budget in budgets:
        spent = await tx_repo.get_category_spend(budget.category, month, year)
        remaining = budget.monthly_limit - spent
        pct = (spent / budget.monthly_limit * 100) if budget.monthly_limit else 0.0

        if pct >= 100:
            status = "exceeded"
        elif pct >= 80:
            status = "warning"
        else:
            status = "ok"

        results.append(
            BudgetStatus(
                category=budget.category,
                monthly_limit=budget.monthly_limit,
                spent=round(spent, 2),
                remaining=round(remaining, 2),
                percent_used=round(pct, 1),
                status=status,
            )
        )

    return results


async def list_budgets(month: int, year: int, db: AsyncSession) -> list[BudgetRead]:
    repo = BudgetRepository(db)
    budgets = await repo.list_by_month(month, year)
    return [BudgetRead.model_validate(b) for b in budgets]
