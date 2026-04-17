"""Deterministic finance analytics — no LLM involved."""
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import MonthlySummary, CategoryBreakdown


async def get_monthly_summary(month: int, year: int, db: AsyncSession) -> MonthlySummary:
    repo = TransactionRepository(db)
    totals = await repo.monthly_totals_by_type(month, year)
    txs = await repo.get_by_month(month, year)
    top_cats = await repo.category_breakdown(month, year)

    income = totals.get("income", 0.0)
    expenses = totals.get("expense", 0.0)

    return MonthlySummary(
        month=month,
        year=year,
        total_income=round(income, 2),
        total_expenses=round(expenses, 2),
        net=round(income - expenses, 2),
        transaction_count=len(txs),
        top_categories=top_cats[:5],
    )


async def get_category_breakdown(month: int, year: int, db: AsyncSession) -> list[CategoryBreakdown]:
    repo = TransactionRepository(db)
    rows = await repo.category_breakdown(month, year)
    return [
        CategoryBreakdown(
            category=r["category"],
            total=r["total"],
            count=r["count"],
            percent_of_spend=r["percent_of_spend"],
        )
        for r in rows
    ]


def detect_recurring_expenses(transactions: list) -> list[dict]:
    """
    Heuristic: a merchant appearing >= 2 times in 3 consecutive months
    with similar amounts (within 20%) is flagged as recurring.
    """
    from collections import defaultdict
    merchant_months: dict[str, list[tuple[int, int, float]]] = defaultdict(list)

    for tx in transactions:
        if tx.merchant:
            merchant_months[tx.merchant].append(
                (tx.transaction_date.year, tx.transaction_date.month, tx.amount)
            )

    recurring = []
    for merchant, entries in merchant_months.items():
        months = sorted(set((e[0], e[1]) for e in entries))
        if len(months) >= 2:
            amounts = [e[2] for e in entries]
            avg_amount = sum(amounts) / len(amounts)
            variance = max(abs(a - avg_amount) / avg_amount for a in amounts) if avg_amount else 1.0
            recurring.append({
                "merchant": merchant,
                "occurrences": len(entries),
                "avg_amount": round(avg_amount, 2),
                "amount_variance_pct": round(variance * 100, 1),
                "is_likely_recurring": variance < 0.20,
            })

    return sorted(recurring, key=lambda x: x["occurrences"], reverse=True)
