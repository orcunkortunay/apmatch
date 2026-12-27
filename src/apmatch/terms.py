"""Finds a cash discount in the text of an invoice, such as "2% discount for payment within 10 days".

E-invoices in CII have fields for it. Everywhere else it is a sentence. It is shown to the person who decides and never
deducted automatically, so a wording that is not understood costs nothing but the hint.
"""

from __future__ import annotations

import re
from decimal import Decimal

from .models import CashDiscount

_PERCENT = r"(?P<percent>\d{1,2}(?:[.,]\d{1,2})?)\s*(?:%|per\s?cent)"
_DAYS = r"(?P<days>\d{1,2})\s*(?:calendar\s+)?days?\b"
_WORD = r"\b(?:discount|skonto)\b"
# Commas and full stops end a pattern: in "30 days net, 2% discount within 10 days" the 30 days do not belong to the 2%.
_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"#SKONTO#TAGE=(?P<days>\d{1,2})#PROZENT=(?P<percent>\d{1,2}(?:\.\d{1,2})?)#",  # how XRechnung writes it
        rf"{_PERCENT}[^.,;%\d]{{0,40}}{_WORD}[^.,;%\d]{{0,60}}\b(?:within|in|paid|payment)\b[^.,;%\d]{{0,20}}{_DAYS}",
        rf"\b(?:within|in)\s+{_DAYS}[^.,;%\d]{{0,30}}{_PERCENT}[^.,;%\d]{{0,30}}{_WORD}",
        r"\b(?P<percent>\d{1,2}(?:\.\d{1,2})?)\s*(?:%|/)\s*(?P<days>\d{1,2})(?:\s*days)?\s*,?\s*net\s*\d{2,3}\b",  # 2/10 net 30
    )
]


def find_cash_discount(text: str) -> CashDiscount | None:
    text = " ".join(text.split())
    for pattern in _PATTERNS:
        if hit := pattern.search(text):
            percent = Decimal(hit["percent"].replace(",", "."))
            return CashDiscount(percent=percent, days=int(hit["days"])) if 0 < percent <= 10 else None
    return None
