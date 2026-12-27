"""Parsing and comparison helpers shared by connectors, extraction and checks."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

_CURRENCY_SYMBOLS = {"€": "EUR", "£": "GBP", "$": "USD"}


def parse_decimal(value: object, decimal_sep: str | None = None) -> Decimal:
    """Parse '1.234,50', '1,234.50', '1 234.50', '(12.00)' or '€ 99'.

    With `decimal_sep` the format is certain. Without it, the last separator is the decimal point,
    unless it is a lone comma or a repeated separator followed by exactly three digits.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Decimal(str(value))
    text = str(value).strip()
    negative = text.startswith("(") and text.endswith(")") or text.endswith("-")
    text = re.sub(r"[^\d.,\-]", "", text).strip("-") if negative else re.sub(r"[^\d.,\-]", "", text)
    if not re.search(r"\d", text):
        raise ValueError(f"not a number: {value!r}")
    if decimal_sep:
        thousands = "," if decimal_sep == "." else "."
        text = text.replace(thousands, "").replace(decimal_sep, ".")
    else:
        last = max(text.rfind("."), text.rfind(","))
        if last != -1:
            sep = text[last]
            digits_after = len(text) - last - 1
            repeated = text.count(sep) > 1
            other = "," if sep == "." else "."
            if repeated or (sep == "," and digits_after == 3 and other not in text):
                text = text.replace(",", "").replace(".", "")
            else:
                text = text[:last].replace(",", "").replace(".", "") + "." + text[last + 1 :]
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"not a number: {value!r}") from exc
    return -number if negative else number


_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d.%m.%Y",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%Y%m%d",
    "%d-%b-%Y",
)


def parse_date(value: object, fmt: str | None = None) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for candidate in (fmt,) if fmt else _DATE_FORMATS:
        try:
            return datetime.strptime(text, candidate).date()
        except ValueError:
            continue
    # 03/04/2026 means different days in different countries. Refuse rather than guess.
    raise ValueError(f"unrecognised or ambiguous date: {value!r}")


def compact(value: str | None) -> str:
    """Uppercase alphanumerics only. For identifiers: PO numbers, tax IDs, IBANs, SKUs."""
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def normalize_invoice_number(value: str | None) -> str:
    """Like `compact`, and drops leading zeros in each digit group, so INV-0042 equals INV 42.

    Zeros go first: once the separator is gone, "010/0261" would hide the second group's zero.
    """
    return compact(re.sub(r"(?<!\d)0+(?=\d)", "", value or ""))


def currency_code(value: str | None) -> str | None:
    if not value:
        return None
    text = value.strip().upper()
    return _CURRENCY_SYMBOLS.get(text, text if re.fullmatch(r"[A-Z]{3}", text) else None)


def looks_like_iban(value: str | None) -> bool:
    """Other account numbers (US, UK domestic) are compared with the vendor record but have no checksum."""
    return bool(re.match(r"[A-Z]{2}\d{2}", compact(value)))


def iban_is_valid(value: str | None) -> bool:
    """ISO 13616 mod-97 check."""
    iban = compact(value)
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", iban):
        return False
    rearranged = iban[4:] + iban[:4]
    return int("".join(str(int(ch, 36)) for ch in rearranged)) % 97 == 1


# Total length per country, to find an IBAN inside running text.
_IBAN_LENGTHS = {
    "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20, "ES": 24, "FI": 18,
    "FR": 27, "GB": 22, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26, "IT": 27, "LI": 21, "LT": 20, "LU": 20,
    "LV": 21, "MT": 31, "NL": 18, "NO": 15, "PL": 28, "PT": 25, "RO": 24, "SE": 24, "SI": 19, "SK": 24, "TR": 26,
}  # fmt: skip


# What stands behind the check digits. Keeps a tax number and the word after it from being read as an account.
_FOUR_LETTERS = {"BG", "GB", "IE", "LV", "MT", "NL", "RO"}
_ONLY_DIGITS = {"AT", "BE", "CZ", "DE", "DK", "EE", "ES", "FI", "HR", "HU", "IS", "LT", "NO", "PL", "PT", "SE", "SI", "SK"}


def _has_iban_form(value: str) -> bool:
    if value[:2] in _FOUR_LETTERS:
        return value[4:8].isalpha()
    return value[:2] not in _ONLY_DIGITS or value[4:].isdigit()


def ibans_in(text: str) -> list[str]:
    """Every valid IBAN printed in a text, with or without spaces."""
    found = []
    for hit in re.finditer(r"(?<![A-Za-z0-9])([A-Z]{2})\d{2}", text):
        length = _IBAN_LENGTHS.get(hit[1])
        candidate = compact(text[hit.start() : hit.start() + 50])[:length] if length else ""
        if iban_is_valid(candidate) and _has_iban_form(candidate) and candidate not in found:
            found.append(candidate)
    return found


def fmt(value: Decimal | None, places: int = 2) -> str:
    if value is None:
        return "-"
    return f"{value:,.{places}f}"


def role_name(value: str) -> str:
    """'head_of_department' -> 'Head of department', 'cfo' -> 'CFO'."""
    words = [w.upper() if w in ("cfo", "ceo", "coo", "it", "hr") else w for w in value.split("_")]
    return " ".join([words[0][:1].upper() + words[0][1:], *words[1:]])


def fmt_qty(value: Decimal | None) -> str:
    if value is None:
        return "-"
    text = f"{value:,.4f}".rstrip("0").rstrip(".")
    return text or "0"
