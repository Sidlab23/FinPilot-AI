"""Transaction field normalization and category mapping."""
from typing import Optional

CATEGORY_ALIASES: dict[str, str] = {
    "food": "Food & Dining",
    "dining": "Food & Dining",
    "restaurant": "Food & Dining",
    "groceries": "Food & Dining",
    "grocery": "Food & Dining",
    "supermarket": "Food & Dining",
    "transport": "Transportation",
    "transportation": "Transportation",
    "travel": "Travel",
    "uber": "Transportation",
    "lyft": "Transportation",
    "gas": "Transportation",
    "fuel": "Transportation",
    "rent": "Housing",
    "housing": "Housing",
    "mortgage": "Housing",
    "utilities": "Utilities",
    "electric": "Utilities",
    "electricity": "Utilities",
    "water": "Utilities",
    "internet": "Utilities",
    "phone": "Utilities",
    "entertainment": "Entertainment",
    "streaming": "Entertainment",
    "netflix": "Entertainment",
    "spotify": "Entertainment",
    "health": "Health & Wellness",
    "medical": "Health & Wellness",
    "pharmacy": "Health & Wellness",
    "gym": "Health & Wellness",
    "fitness": "Health & Wellness",
    "shopping": "Shopping",
    "clothing": "Shopping",
    "amazon": "Shopping",
    "education": "Education",
    "subscription": "Subscriptions",
    "salary": "Income",
    "paycheck": "Income",
    "freelance": "Income",
    "investment": "Investments",
    "savings": "Savings",
}

PAYMENT_METHOD_ALIASES: dict[str, str] = {
    "cc": "Credit Card",
    "credit": "Credit Card",
    "debit": "Debit Card",
    "cash": "Cash",
    "bank transfer": "Bank Transfer",
    "wire": "Bank Transfer",
    "paypal": "PayPal",
    "venmo": "Venmo",
    "zelle": "Zelle",
}


def normalize_category(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    key = raw.strip().lower()
    return CATEGORY_ALIASES.get(key, raw.strip().title())


def normalize_payment_method(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    key = raw.strip().lower()
    return PAYMENT_METHOD_ALIASES.get(key, raw.strip().title())


def normalize_merchant(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    return raw.strip().title()
