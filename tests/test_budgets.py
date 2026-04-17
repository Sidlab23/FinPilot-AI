import pytest
from httpx import AsyncClient
from datetime import date


@pytest.mark.asyncio
async def test_create_budget(client: AsyncClient):
    today = date.today()
    payload = {
        "category": "Food & Dining",
        "monthly_limit": 500.0,
        "month": today.month,
        "year": today.year,
    }
    resp = await client.post("/budgets/", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["monthly_limit"] == 500.0
    assert data["category"] == "Food & Dining"


@pytest.mark.asyncio
async def test_budget_check_ok(client: AsyncClient):
    today = date.today()
    await client.post("/budgets/", json={
        "category": "Shopping",
        "monthly_limit": 300.0,
        "month": today.month,
        "year": today.year,
    })
    await client.post("/transactions/", json={
        "type": "expense",
        "amount": 50.0,
        "category": "Shopping",
        "transaction_date": str(today),
        "source": "manual",
    })

    resp = await client.get(f"/budgets/check?month={today.month}&year={today.year}")
    assert resp.status_code == 200
    checks = {r["category"]: r for r in resp.json()}
    assert checks["Shopping"]["status"] == "ok"
    assert checks["Shopping"]["spent"] == 50.0


@pytest.mark.asyncio
async def test_budget_check_exceeded(client: AsyncClient):
    today = date.today()
    await client.post("/budgets/", json={
        "category": "Entertainment",
        "monthly_limit": 30.0,
        "month": today.month,
        "year": today.year,
    })
    await client.post("/transactions/", json={
        "type": "expense",
        "amount": 50.0,
        "category": "Entertainment",
        "transaction_date": str(today),
        "source": "manual",
    })

    resp = await client.get(f"/budgets/check?month={today.month}&year={today.year}")
    checks = {r["category"]: r for r in resp.json()}
    assert checks["Entertainment"]["status"] == "exceeded"
