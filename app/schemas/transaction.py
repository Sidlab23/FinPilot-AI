from datetime import date, datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator


class TransactionCreate(BaseModel):
    type: Literal["expense", "income", "transfer"]
    amount: float = Field(..., gt=0)
    currency: str = Field(default="USD", max_length=10)
    merchant: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    transaction_date: date
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    source: Literal["chat", "manual", "ocr", "import"] = "manual"

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, v: str) -> str:
        return v.upper()

    @field_validator("category", "subcategory", "merchant")
    @classmethod
    def strip_strings(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().title() if v else None


class TransactionRead(TransactionCreate):
    id: int
    needs_clarification: bool
    confidence: float
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionUpdate(BaseModel):
    type: Optional[Literal["expense", "income", "transfer"]] = None
    amount: Optional[float] = Field(None, gt=0)
    currency: Optional[str] = None
    merchant: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    transaction_date: Optional[date] = None
    payment_method: Optional[str] = None
    notes: Optional[str] = None
