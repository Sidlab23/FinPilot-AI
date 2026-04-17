"""Resolve relative date expressions to absolute dates."""
from datetime import date, timedelta
from dateutil import parser as dateutil_parser


_RELATIVE_MAP: dict[str, int] = {
    "today": 0,
    "yesterday": -1,
    "day before yesterday": -2,
}

_WEEK_MAP: dict[str, int] = {
    "last week": -7,
    "this week": 0,
    "last monday": None,
}


def parse_date(raw: str | None) -> date:
    """
    Parse a date string that may be relative (today, yesterday, last week)
    or an absolute date (2024-01-15, January 15 2024, etc.).
    Falls back to today if parsing fails.
    """
    if not raw:
        return date.today()

    normalized = raw.strip().lower()

    if normalized in _RELATIVE_MAP:
        return date.today() + timedelta(days=_RELATIVE_MAP[normalized])

    if normalized == "last week":
        return date.today() - timedelta(days=7)

    if normalized.startswith("last "):
        weekday_name = normalized[5:]
        weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        if weekday_name in weekdays:
            target = weekdays.index(weekday_name)
            today_wd = date.today().weekday()
            days_back = (today_wd - target) % 7 or 7
            return date.today() - timedelta(days=days_back)

    try:
        return dateutil_parser.parse(raw, fuzzy=True).date()
    except Exception:
        return date.today()
