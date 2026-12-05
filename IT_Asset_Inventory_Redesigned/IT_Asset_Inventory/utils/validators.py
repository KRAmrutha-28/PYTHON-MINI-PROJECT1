"""utils/validators.py - reusable validation helpers."""
import re
from datetime import datetime, date

DATE_FMT = "%Y-%m-%d"


def parse_date(text):
    """Return a date for 'YYYY-MM-DD' text, or None if invalid."""
    try:
        return datetime.strptime(str(text).strip(), DATE_FMT).date()
    except (ValueError, TypeError):
        return None


def required_missing(fields):
    """fields = {'Label': value}. Returns the labels that are empty."""
    return [label for label, value in fields.items() if not str(value).strip()]


def is_valid_email(email):
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(email).strip()) is not None


def to_cost(text):
    """Convert text to a non-negative float, or None if invalid."""
    try:
        value = float(str(text).strip() or 0)
    except ValueError:
        return None
    return value if value >= 0 else None


def warranty_state(exp_text, today=None):
    """Return 'expired', 'soon' (expires within 30 days) or 'ok'."""
    exp = parse_date(exp_text)
    if exp is None:
        return ""
    days = (exp - (today or date.today())).days
    if days < 0:
        return "expired"
    return "soon" if days <= 30 else "ok"
