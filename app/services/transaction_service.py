"""Transaction parsing and CRUD orchestration service."""
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from app.clients.ollama_client import get_ollama_client
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import ExtractedTransaction
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionUpdate
from app.utils.date_parser import parse_date
from app.utils.normalizer import normalize_category, normalize_merchant, normalize_payment_method
from app.core.logging import get_logger

logger = get_logger(__name__)

_PARSE_SYSTEM = (
    "You are a financial data extraction assistant. "
    "Extract transaction details from the user's natural language input. "
    "Be precise about amounts and dates. If uncertain, flag needs_clarification=true."
)


async def parse_and_create_transaction(text: str, db: AsyncSession) -> TransactionRead:
    """
    NL → LLM structured extraction → normalize → validate → persist.
    The LLM extracts intent; all DB writes go through schema validation.
    """
    client = get_ollama_client()
    extracted: ExtractedTransaction = await client.generate_structured(
        prompt=f"Extract the financial transaction from this text: {text!r}",
        schema_class=ExtractedTransaction,
        system=_PARSE_SYSTEM,
    )

    resolved_date = parse_date(extracted.transaction_date) if extracted.transaction_date else date.today()

    create_data = TransactionCreate(
        type=extracted.type,
        amount=extracted.amount,
        currency=extracted.currency or "USD",
        merchant=normalize_merchant(extracted.merchant),
        category=normalize_category(extracted.category),
        subcategory=extracted.subcategory,
        transaction_date=resolved_date,
        payment_method=normalize_payment_method(extracted.payment_method),
        notes=extracted.notes,
        source="chat",
    )

    repo = TransactionRepository(db)
    tx = await repo.create(
        create_data,
        confidence=extracted.confidence,
        needs_clarification=extracted.needs_clarification,
    )
    logger.info("transaction_created", id=tx.id, amount=tx.amount, category=tx.category)
    return TransactionRead.model_validate(tx)


async def get_transaction(tx_id: int, db: AsyncSession) -> TransactionRead | None:
    repo = TransactionRepository(db)
    tx = await repo.get_by_id(tx_id)
    return TransactionRead.model_validate(tx) if tx else None


async def list_transactions(
    db: AsyncSession,
    limit: int = 100,
    offset: int = 0,
    category: str | None = None,
    type_filter: str | None = None,
) -> list[TransactionRead]:
    repo = TransactionRepository(db)
    txs = await repo.list_all(limit=limit, offset=offset, category=category, type_filter=type_filter)
    return [TransactionRead.model_validate(t) for t in txs]


async def update_transaction(tx_id: int, data: TransactionUpdate, db: AsyncSession) -> TransactionRead | None:
    repo = TransactionRepository(db)
    tx = await repo.update(tx_id, data)
    return TransactionRead.model_validate(tx) if tx else None


async def delete_transaction(tx_id: int, db: AsyncSession) -> bool:
    repo = TransactionRepository(db)
    return await repo.delete(tx_id)


async def create_manual_transaction(data: TransactionCreate, db: AsyncSession) -> TransactionRead:
    repo = TransactionRepository(db)
    tx = await repo.create(data)
    return TransactionRead.model_validate(tx)
