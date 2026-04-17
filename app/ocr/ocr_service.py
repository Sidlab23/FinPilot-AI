"""
OCR ingestion: image → text → LLM extraction → TransactionCreate.
EasyOCR is used locally with no external API calls.
"""
import io
from sqlalchemy.ext.asyncio import AsyncSession
from app.clients.ollama_client import get_ollama_client
from app.schemas.llm import ExtractedTransaction
from app.schemas.transaction import TransactionCreate, TransactionRead
from app.services.transaction_service import create_manual_transaction
from app.utils.date_parser import parse_date
from app.utils.normalizer import normalize_category, normalize_merchant, normalize_payment_method
from app.core.config import get_settings
from app.core.logging import get_logger
from datetime import date

logger = get_logger(__name__)
settings = get_settings()

_OCR_SYSTEM = (
    "You are a receipt parsing assistant. Extract the transaction details from the OCR text of a receipt. "
    "Identify merchant, amount, date, and category. Be conservative — only extract what you can clearly see."
)


def _run_easyocr(image_bytes: bytes) -> str:
    """Run EasyOCR on image bytes and return joined text."""
    try:
        import easyocr
        import numpy as np
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img_array = np.array(img)
        langs = settings.ocr_languages.split(",")
        reader = easyocr.Reader(langs, gpu=False, verbose=False)
        results = reader.readtext(img_array, detail=0)
        return " ".join(results)
    except ImportError:
        raise RuntimeError("EasyOCR is not installed. Run: pip install easyocr")


async def process_receipt_image(
    image_bytes: bytes,
    db: AsyncSession,
) -> TransactionRead:
    """OCR image → extract text → LLM parse → save transaction."""
    raw_text = _run_easyocr(image_bytes)
    logger.info("ocr_text_extracted", char_count=len(raw_text))

    client = get_ollama_client()
    extracted: ExtractedTransaction = await client.generate_structured(
        prompt=f"Parse this receipt OCR text into a transaction:\n\n{raw_text}",
        schema_class=ExtractedTransaction,
        system=_OCR_SYSTEM,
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
        source="ocr",
    )

    return await create_manual_transaction(create_data, db)
