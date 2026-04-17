import pytest
from httpx import AsyncClient
from datetime import date


@pytest.mark.asyncio
async def test_monthly_summary_empty(client: AsyncClient):
    resp = await client.get("/reports/monthly-summary?month=1&year=2000")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_expenses"] == 0.0
    assert data["total_income"] == 0.0
    assert data["net"] == 0.0


@pytest.mark.asyncio
async def test_monthly_summary_with_data(client: AsyncClient):
    today = date.today()
    for amount, type_ in [(100.0, "expense"), (200.0, "expense"), (1000.0, "income")]:
        await client.post("/transactions/", json={
            "type": type_,
            "amount": amount,
            "transaction_date": str(today),
            "source": "manual",
        })

    resp = await client.get(f"/reports/monthly-summary?month={today.month}&year={today.year}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_expenses"] == 300.0
    assert data["total_income"] == 1000.0
    assert data["net"] == 700.0


@pytest.mark.asyncio
async def test_category_breakdown(client: AsyncClient):
    today = date.today()
    for cat, amount in [("Food & Dining", 50.0), ("Food & Dining", 30.0), ("Shopping", 100.0)]:
        await client.post("/transactions/", json={
            "type": "expense",
            "amount": amount,
            "category": cat,
            "transaction_date": str(today),
            "source": "manual",
        })

    resp = await client.get(f"/reports/category-breakdown?month={today.month}&year={today.year}")
    assert resp.status_code == 200
    categories = {r["category"]: r["total"] for r in resp.json()}
    assert categories["Food & Dining"] == 80.0
    assert categories["Shopping"] == 100.0
