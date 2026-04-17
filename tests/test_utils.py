import pytest
from datetime import date, timedelta
from app.utils.date_parser import parse_date
from app.utils.normalizer import normalize_category, normalize_merchant, normalize_payment_method


def test_parse_date_today():
    assert parse_date("today") == date.today()


def test_parse_date_yesterday():
    assert parse_date("yesterday") == date.today() - timedelta(days=1)


def test_parse_date_absolute():
    assert parse_date("2024-03-15") == date(2024, 3, 15)


def test_parse_date_none():
    assert parse_date(None) == date.today()


def test_parse_date_fallback():
    result = parse_date("not a date at all xyzzy")
    assert result == date.today()


def test_normalize_category_known():
    assert normalize_category("food") == "Food & Dining"
    assert normalize_category("uber") == "Transportation"
    assert normalize_category("netflix") == "Entertainment"


def test_normalize_category_unknown():
    result = normalize_category("hobbies")
    assert result == "Hobbies"


def test_normalize_category_none():
    assert normalize_category(None) is None


def test_normalize_merchant():
    assert normalize_merchant("  whole foods  ") == "Whole Foods"
    assert normalize_merchant(None) is None


def test_normalize_payment_method():
    assert normalize_payment_method("cc") == "Credit Card"
    assert normalize_payment_method("debit") == "Debit Card"
