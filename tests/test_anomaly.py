import pytest
from httpx import AsyncClient
from datetime import date, timedelta


@pytest.mark.asyncio
async def test_anomaly_detection_insufficient_data(client: AsyncClient):
    """With < 5 transactions, no anomalies should be flagged."""
    resp = await client.get("/anomalies/run")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_anomaly_detection_with_outlier(client: AsyncClient):
    """Insert normal transactions plus one extreme outlier; expect outlier flagged."""
    base = date.today() - timedelta(days=30)
    normal_amounts = [45.0, 52.0, 48.0, 50.0, 47.0, 51.0, 49.0, 46.0]
    for i, amount in enumerate(normal_amounts):
        await client.post("/transactions/", json={
            "type": "expense",
            "amount": amount,
            "category": "Food & Dining",
            "transaction_date": str(base + timedelta(days=i)),
            "source": "manual",
        })

    # Extreme outlier
    await client.post("/transactions/", json={
        "type": "expense",
        "amount": 5000.0,
        "category": "Food & Dining",
        "transaction_date": str(date.today()),
        "source": "manual",
    })

    resp = await client.get("/anomalies/run")
    assert resp.status_code == 200
    results = resp.json()
    anomaly_amounts = [r["amount"] for r in results]
    assert 5000.0 in anomaly_amounts
