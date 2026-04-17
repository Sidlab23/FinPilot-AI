import pytest
from httpx import AsyncClient
from datetime import date


@pytest.mark.asyncio
async def test_create_transaction_manual(client: AsyncClient):
    payload = {
        "type": "expense",
        "amount": 45.50,
        "currency": "USD",
        "merchant": "Whole Foods",
        "category": "Food & Dining",
        "transaction_date": str(date.today()),
        "source": "manual",
    }
    resp = await client.post("/transactions/", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["amount"] == 45.50
    assert data["type"] == "expense"
    assert data["id"] is not None


@pytest.mark.asyncio
async def test_get_transaction(client: AsyncClient):
    payload = {
        "type": "income",
        "amount": 3000.0,
        "currency": "USD",
        "category": "Income",
        "transaction_date": str(date.today()),
        "source": "manual",
    }
    create_resp = await client.post("/transactions/", json=payload)
    tx_id = create_resp.json()["id"]

    get_resp = await client.get(f"/transactions/{tx_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == tx_id


@pytest.mark.asyncio
async def test_list_transactions(client: AsyncClient):
    for i in range(3):
        await client.post("/transactions/", json={
            "type": "expense",
            "amount": float(10 + i),
            "transaction_date": str(date.today()),
            "source": "manual",
        })
    resp = await client.get("/transactions/")
    assert resp.status_code == 200
    assert len(resp.json()) >= 3


@pytest.mark.asyncio
async def test_update_transaction(client: AsyncClient):
    create_resp = await client.post("/transactions/", json={
        "type": "expense",
        "amount": 20.0,
        "transaction_date": str(date.today()),
        "source": "manual",
    })
    tx_id = create_resp.json()["id"]

    patch_resp = await client.patch(f"/transactions/{tx_id}", json={"amount": 25.0})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["amount"] == 25.0


@pytest.mark.asyncio
async def test_delete_transaction(client: AsyncClient):
    create_resp = await client.post("/transactions/", json={
        "type": "expense",
        "amount": 10.0,
        "transaction_date": str(date.today()),
        "source": "manual",
    })
    tx_id = create_resp.json()["id"]

    del_resp = await client.delete(f"/transactions/{tx_id}")
    assert del_resp.status_code == 204

    get_resp = await client.get(f"/transactions/{tx_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_get_nonexistent_transaction(client: AsyncClient):
    resp = await client.get("/transactions/99999")
    assert resp.status_code == 404
