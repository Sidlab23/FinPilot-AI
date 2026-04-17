from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionUpdate
from app.services import transaction_service

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/parse", response_model=TransactionRead, status_code=201)
async def parse_transaction(
    payload: dict,
    db: AsyncSession = Depends(get_db),
):
    """Parse a natural language transaction description and save it."""
    text = payload.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="'text' field is required")
    return await transaction_service.parse_and_create_transaction(text, db)


@router.post("/", response_model=TransactionRead, status_code=201)
async def create_transaction(
    data: TransactionCreate,
    db: AsyncSession = Depends(get_db),
):
    """Manually create a transaction with structured data."""
    return await transaction_service.create_manual_transaction(data, db)


@router.get("/", response_model=list[TransactionRead])
async def list_transactions(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    category: str | None = None,
    type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await transaction_service.list_transactions(db, limit, offset, category, type)


@router.get("/{tx_id}", response_model=TransactionRead)
async def get_transaction(tx_id: int, db: AsyncSession = Depends(get_db)):
    tx = await transaction_service.get_transaction(tx_id, db)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


@router.patch("/{tx_id}", response_model=TransactionRead)
async def update_transaction(
    tx_id: int,
    data: TransactionUpdate,
    db: AsyncSession = Depends(get_db),
):
    tx = await transaction_service.update_transaction(tx_id, data, db)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


@router.delete("/{tx_id}", status_code=204)
async def delete_transaction(tx_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await transaction_service.delete_transaction(tx_id, db)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
