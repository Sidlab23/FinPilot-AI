"""
Seed the database with realistic sample data for demos and local testing.

Run:
    python scripts/seed_data.py
"""
from __future__ import annotations

import asyncio
import os
import random
import sys
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from sqlalchemy import delete

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.db.base import AsyncSessionLocal, init_db
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.repositories.budget_repo import BudgetRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import BudgetCreate
from app.schemas.transaction import TransactionCreate


CURRENT_YEAR = 2026
CURRENT_MONTH = 4
START_YEAR = 2025
START_MONTH = 1

CATEGORIES: dict[str, dict[str, object]] = {
    "Housing": {
        "budget": 1850.0,
        "expense_merchants": ["Apartment Rent"],
        "expense_range": (1750.0, 1825.0),
        "expense_count": (1, 1),
        "payment_methods": ["Bank Transfer"],
        "subcategories": [None],
    },
    "Food & Dining": {
        "budget": 720.0,
        "expense_merchants": [
            "Whole Foods",
            "Trader Joe's",
            "Chipotle",
            "Sweetgreen",
            "Starbucks",
        ],
        "expense_range": (14.0, 138.0),
        "expense_count": (6, 10),
        "payment_methods": ["Credit Card", "Debit Card"],
        "subcategories": ["Groceries", "Dining Out", "Coffee"],
    },
    "Transportation": {
        "budget": 260.0,
        "expense_merchants": ["Shell", "Chevron", "Uber", "Lyft", "Metro Card Reload"],
        "expense_range": (11.0, 78.0),
        "expense_count": (3, 6),
        "payment_methods": ["Credit Card", "Debit Card"],
        "subcategories": ["Fuel", "Rideshare", "Transit"],
    },
    "Utilities": {
        "budget": 240.0,
        "expense_merchants": ["Electric Bill", "Internet Bill", "Water Utility"],
        "expense_range": (38.0, 115.0),
        "expense_count": (2, 3),
        "payment_methods": ["Bank Transfer", "Debit Card"],
        "subcategories": ["Electricity", "Internet", "Water"],
    },
    "Entertainment": {
        "budget": 180.0,
        "expense_merchants": ["Netflix", "Spotify", "AMC Theatres", "Steam"],
        "expense_range": (9.99, 54.0),
        "expense_count": (2, 4),
        "payment_methods": ["Credit Card"],
        "subcategories": ["Streaming", "Movies", "Gaming"],
    },
    "Shopping": {
        "budget": 420.0,
        "expense_merchants": ["Amazon", "Target", "Nike", "Apple Store", "Best Buy"],
        "expense_range": (28.0, 240.0),
        "expense_count": (2, 5),
        "payment_methods": ["Credit Card", "Debit Card"],
        "subcategories": ["Home", "Clothing", "Electronics", "Misc"],
    },
    "Health & Wellness": {
        "budget": 240.0,
        "expense_merchants": ["CVS Pharmacy", "Gym Membership", "Walgreens", "One Medical"],
        "expense_range": (18.0, 149.0),
        "expense_count": (2, 4),
        "payment_methods": ["Credit Card", "Debit Card"],
        "subcategories": ["Pharmacy", "Fitness", "Medical"],
    },
    "Subscriptions": {
        "budget": 120.0,
        "expense_merchants": ["OpenAI", "GitHub", "Notion", "Adobe"],
        "expense_range": (8.0, 79.0),
        "expense_count": (2, 3),
        "payment_methods": ["Credit Card"],
        "subcategories": ["AI Tools", "Software", "Productivity"],
    },
}

INCOME_STREAMS = [
    ("Salary", 4650.0, 4950.0, "Income", "Salary", "Bank Transfer"),
    ("Freelance Project", 650.0, 1400.0, "Income", "Freelance", "Bank Transfer"),
    ("Tax Refund", 450.0, 900.0, "Income", "Refund", "Bank Transfer"),
    ("Cashback Reward", 20.0, 55.0, "Income", "Cashback", "Credit Card"),
]

TRANSFERS = [
    ("Brokerage Transfer", 450.0, 900.0, "Savings", "Investments", "Bank Transfer"),
    ("Emergency Fund Transfer", 250.0, 450.0, "Savings", "Emergency Fund", "Bank Transfer"),
]


def month_iter(start_year: int, start_month: int, end_year: int, end_month: int) -> Iterable[tuple[int, int]]:
    year = start_year
    month = start_month
    while (year, month) <= (end_year, end_month):
        yield year, month
        month += 1
        if month == 13:
            month = 1
            year += 1


def days_in_month(year: int, month: int) -> int:
    if month == 12:
        return (date(year + 1, 1, 1) - date(year, month, 1)).days
    return (date(year, month + 1, 1) - date(year, month, 1)).days


def money(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01")))


def build_transactions() -> list[TransactionCreate]:
    rng = random.Random(42)
    transactions: list[TransactionCreate] = []

    months = list(month_iter(START_YEAR, START_MONTH, CURRENT_YEAR, CURRENT_MONTH))

    for index, (year, month) in enumerate(months):
        monthly_salary = rng.uniform(INCOME_STREAMS[0][1], INCOME_STREAMS[0][2])
        transactions.append(
            TransactionCreate(
                type="income",
                amount=money(monthly_salary),
                merchant=INCOME_STREAMS[0][0],
                category=INCOME_STREAMS[0][3],
                subcategory=INCOME_STREAMS[0][4],
                transaction_date=date(year, month, 1),
                payment_method=INCOME_STREAMS[0][5],
                notes="Primary paycheck",
                source="import",
            )
        )

        if month in {2, 5, 8, 11}:
            freelance_amount = rng.uniform(INCOME_STREAMS[1][1], INCOME_STREAMS[1][2])
            transactions.append(
                TransactionCreate(
                    type="income",
                    amount=money(freelance_amount),
                    merchant=INCOME_STREAMS[1][0],
                    category=INCOME_STREAMS[1][3],
                    subcategory=INCOME_STREAMS[1][4],
                    transaction_date=date(year, month, min(26, days_in_month(year, month))),
                    payment_method=INCOME_STREAMS[1][5],
                    notes="Side consulting work",
                    source="import",
                )
            )

        if month == 4:
            refund_amount = rng.uniform(INCOME_STREAMS[2][1], INCOME_STREAMS[2][2])
            transactions.append(
                TransactionCreate(
                    type="income",
                    amount=money(refund_amount),
                    merchant=INCOME_STREAMS[2][0],
                    category=INCOME_STREAMS[2][3],
                    subcategory=INCOME_STREAMS[2][4],
                    transaction_date=date(year, month, 10),
                    payment_method=INCOME_STREAMS[2][5],
                    notes="Annual tax refund",
                    source="import",
                )
            )

        cashback_amount = rng.uniform(INCOME_STREAMS[3][1], INCOME_STREAMS[3][2])
        transactions.append(
            TransactionCreate(
                type="income",
                amount=money(cashback_amount),
                merchant=INCOME_STREAMS[3][0],
                category=INCOME_STREAMS[3][3],
                subcategory=INCOME_STREAMS[3][4],
                transaction_date=date(year, month, min(27, days_in_month(year, month))),
                payment_method=INCOME_STREAMS[3][5],
                notes="Card rewards sweep",
                source="import",
            )
        )

        if index >= 6:
            transfer_name, low, high, category, subcategory, method = TRANSFERS[index % len(TRANSFERS)]
            transfer_amount = rng.uniform(low, high)
            transactions.append(
                TransactionCreate(
                    type="transfer",
                    amount=money(transfer_amount),
                    merchant=transfer_name,
                    category=category,
                    subcategory=subcategory,
                    transaction_date=date(year, month, min(3, days_in_month(year, month))),
                    payment_method=method,
                    notes="Automatic savings move",
                    source="import",
                )
            )

        for category_name, config in CATEGORIES.items():
            expense_min, expense_max = config["expense_range"]  # type: ignore[index]
            count_min, count_max = config["expense_count"]  # type: ignore[index]
            merchants = config["expense_merchants"]  # type: ignore[index]
            payment_methods = config["payment_methods"]  # type: ignore[index]
            subcategories = config["subcategories"]  # type: ignore[index]

            expense_count = rng.randint(count_min, count_max)
            used_days: set[int] = set()

            for _ in range(expense_count):
                day = rng.randint(1, days_in_month(year, month))
                while day in used_days:
                    day = rng.randint(1, days_in_month(year, month))
                used_days.add(day)

                amount = rng.uniform(expense_min, expense_max)
                merchant = rng.choice(merchants)
                payment_method = rng.choice(payment_methods)
                subcategory = rng.choice(subcategories)

                # Keep recurring bills stable so reports and recurrence heuristics look realistic.
                if merchant in {"Apartment Rent", "Electric Bill", "Internet Bill", "Netflix", "Spotify", "Gym Membership"}:
                    amount = {
                        "Apartment Rent": rng.uniform(1775.0, 1815.0),
                        "Electric Bill": rng.uniform(68.0, 102.0),
                        "Internet Bill": rng.uniform(55.0, 75.0),
                        "Netflix": 15.49,
                        "Spotify": 10.99,
                        "Gym Membership": 89.0,
                    }[merchant]

                notes = None
                if category_name == "Food & Dining" and subcategory == "Groceries":
                    notes = "Weekly grocery run"
                elif category_name == "Subscriptions":
                    notes = "Recurring software subscription"

                transactions.append(
                    TransactionCreate(
                        type="expense",
                        amount=money(amount),
                        merchant=merchant,
                        category=category_name,
                        subcategory=subcategory,
                        transaction_date=date(year, month, day),
                        payment_method=payment_method,
                        notes=notes,
                        source="import",
                    )
                )

        # Hand-place a few obvious anomalies so the anomaly detector has something meaningful to flag.
        if (year, month) == (2025, 7):
            transactions.append(
                TransactionCreate(
                    type="expense",
                    amount=1899.0,
                    merchant="Apple Store",
                    category="Shopping",
                    subcategory="Electronics",
                    transaction_date=date(year, month, 18),
                    payment_method="Credit Card",
                    notes="Laptop replacement",
                    source="import",
                )
            )
        if (year, month) == (2025, 12):
            transactions.append(
                TransactionCreate(
                    type="expense",
                    amount=640.0,
                    merchant="United Airlines",
                    category="Transportation",
                    subcategory="Travel",
                    transaction_date=date(year, month, 22),
                    payment_method="Credit Card",
                    notes="Holiday travel",
                    source="import",
                )
            )
        if (year, month) == (CURRENT_YEAR, CURRENT_MONTH):
            transactions.append(
                TransactionCreate(
                    type="expense",
                    amount=980.0,
                    merchant="Best Buy",
                    category="Shopping",
                    subcategory="Electronics",
                    transaction_date=date(year, month, 6),
                    payment_method="Credit Card",
                    notes="Monitor and accessories",
                    source="import",
                )
            )
            transactions.append(
                TransactionCreate(
                    type="expense",
                    amount=320.0,
                    merchant="Emergency Vet",
                    category="Health & Wellness",
                    subcategory="Medical",
                    transaction_date=date(year, month, 14),
                    payment_method="Credit Card",
                    notes="Unexpected pet care",
                    source="import",
                )
            )

    transactions.sort(key=lambda tx: (tx.transaction_date, tx.amount, tx.type))
    return transactions


def build_budgets() -> list[BudgetCreate]:
    budgets: list[BudgetCreate] = []
    for year, month in month_iter(START_YEAR, START_MONTH, CURRENT_YEAR, CURRENT_MONTH):
        for category_name, config in CATEGORIES.items():
            budgets.append(
                BudgetCreate(
                    category=category_name,
                    monthly_limit=float(config["budget"]),  # type: ignore[index]
                    month=month,
                    year=year,
                )
            )
    return budgets


async def reset_tables() -> None:
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Budget))
        await db.execute(delete(Transaction))
        await db.commit()


async def seed() -> None:
    transactions = build_transactions()
    budgets = build_budgets()

    await init_db()
    await reset_tables()

    async with AsyncSessionLocal() as db:
        tx_repo = TransactionRepository(db)
        budget_repo = BudgetRepository(db)

        print("Seeding transactions...")
        for transaction in transactions:
            await tx_repo.create(transaction)
        print(f"  Inserted {len(transactions)} transactions.")

        print("Seeding budgets...")
        for budget in budgets:
            await budget_repo.create_or_update(budget)
        print(f"  Inserted {len(budgets)} budgets.")

    print(f"Seeded demo data for {START_MONTH:02d}/{START_YEAR} through {CURRENT_MONTH:02d}/{CURRENT_YEAR}.")


if __name__ == "__main__":
    asyncio.run(seed())
