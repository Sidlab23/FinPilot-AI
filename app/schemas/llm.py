"""Pydantic schemas used for structured LLM outputs via Ollama."""
from datetime import date
from typing import Optional, Literal
from pydantic import BaseModel, Field


class IntentClassification(BaseModel):
    """LLM output: classify user intent."""
    intent: Literal[
        "add_transaction",
        "query_report",
        "check_budget",
        "detect_anomaly",
        "get_forecast",
        "query_document",
        "general_question",
        "unknown",
    ]
    confidence: float = Field(..., ge=0.0, le=1.0)
    entities: dict[str, str] = Field(default_factory=dict)


class ExtractedTransaction(BaseModel):
    """LLM output: structured transaction extracted from natural language."""
    type: Literal["expense", "income", "transfer"]
    amount: float = Field(..., gt=0)
    currency: str = Field(default="USD")
    merchant: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    transaction_date: Optional[str] = None  # LLM returns string; normalized downstream
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    needs_clarification: bool = False
    clarification_reason: Optional[str] = None


class BudgetCreate(BaseModel):
    """Input schema for creating a budget."""
    category: str
    monthly_limit: float = Field(..., gt=0)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000)


class BudgetRead(BudgetCreate):
    id: int
    model_config = {"from_attributes": True}


class BudgetStatus(BaseModel):
    category: str
    monthly_limit: float
    spent: float
    remaining: float
    percent_used: float
    status: Literal["ok", "warning", "exceeded"]


class ReportQuery(BaseModel):
    month: int = Field(..., ge=1, le=12)
    year: int
    category: Optional[str] = None


class MonthlySummary(BaseModel):
    month: int
    year: int
    total_income: float
    total_expenses: float
    net: float
    transaction_count: int
    top_categories: list[dict]


class CategoryBreakdown(BaseModel):
    category: str
    total: float
    count: int
    percent_of_spend: float


class AnomalyResult(BaseModel):
    transaction_id: int
    amount: float
    merchant: Optional[str]
    category: Optional[str]
    anomaly_score: float
    is_anomaly: bool
    reason: str


class ForecastResult(BaseModel):
    month: int
    year: int
    predicted_spend: float
    confidence_note: str
    method: str


class RAGAnswer(BaseModel):
    question: str
    answer: str
    sources: list[str]
    grounded: bool
