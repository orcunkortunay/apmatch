"""E-invoices are exact data, so no model is involved. Finds out which of the two European formats (EN 16931) a file has:

- UBL, used by Peppol and XRechnung
- CII, used by XRechnung, and inside the PDF of ZUGFeRD and Factur-X invoices
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import NamedTuple
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from ..models import ExtractedDocument, Invoice
from ..normalize import fmt, parse_date
from .errors import ExtractionError

# Document types of UNTDID 1001, as far as EN 16931 allows them.
CREDIT_NOTES = {"81", "83", "261", "262", "296", "308", "381", "396", "420", "458", "532"}
ORDINARY = {"80", "82", "84", "326", "380", "383", "388", "389", "390", "393", "395", "575", "623", "780", "875", "876", "877"}
SPECIAL = {
    "71": "a request for payment", "325": "a pro forma invoice", "384": "a correction of an earlier invoice",
    "386": "an invoice for a payment in advance", "751": "information for the accounts, not a request to pay",
}  # fmt: skip
CENTS = Decimal("0.05")


class Rest(NamedTuple):
    """What an e-invoice says besides the invoice itself."""

    type_code: str | None
    prepaid: Decimal | None
    rounding: Decimal | None
    payable: Decimal | None


def name_of(element: Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def find(node: Element | None, path: str) -> list[Element]:
    """All elements under this path of local names. Prefixes are ignored, because every program picks its own."""
    nodes = [node] if node is not None else []
    for name in path.split("/"):
        nodes = [child for n in nodes for child in n if name_of(child) == name]
    return nodes


def first(node: Element | None, path: str) -> Element | None:
    return next(iter(find(node, path)), None)


def text(node: Element | None, *paths: str) -> str | None:
    for path in paths:
        for found in find(node, path):
            if found.text and found.text.strip():
                return found.text.strip()
    return None


def decimal(value: str | None) -> Decimal:
    """Only what XML allows. Python would also take "NaN", "1_000" and "1e30"."""
    value = (value or "").strip()
    if not re.fullmatch(r"[+-]?(\d{1,15}(\.\d*)?|\.\d+)", value, re.ASCII):
        raise ValueError(f"'{value[:40]}' is not an amount")
    return Decimal(value)


def number(node: Element | None, *paths: str) -> Decimal | None:
    value = text(node, *paths)
    return decimal(value) if value is not None else None


def day(value: str | None) -> date | None:
    """XML dates may end with a time or a time zone, as in 2026-12-09+01:00."""
    if not value:
        return None
    iso = re.match(r"\d{4}-\d{2}-\d{2}(?=$|T|Z|[+-]\d{2}:)", value)
    found = parse_date(iso.group() if iso else value)
    if not 1990 <= found.year <= 2200:
        raise ValueError(f"{found} is no plausible date")
    return found


def in_currency(node: Element | None, path: str, currency: str | None) -> Decimal | None:
    """The VAT total may be given twice, once in the seller's own currency."""
    amounts = [x for x in find(node, path) if x.text and x.text.strip()]
    right = [x for x in amounts if x.get("currencyID") in (None, currency)]
    return decimal((right or amounts)[0].text) if amounts else None


def unit_price(quantity: Decimal, price: Decimal, total: Decimal, adjustment: Decimal) -> Decimal:
    """The price after discounts and charges of this line, because that is the price to compare with the order.

    If the line does not add up, the printed price stays, and the check of the sums reports it."""
    if adjustment and quantity and abs(quantity * price + adjustment - total) <= CENTS:
        return total / quantity
    return price


def _words(root: Element) -> str:
    """All text of the file. Attached files are left out."""
    parts = [x.text.strip() for x in root.iter() if x.text and x.text.strip() and "BinaryObject" not in name_of(x)]
    return "\n".join(parts)


def read_xml(data: bytes) -> ExtractedDocument:
    from . import cii, ubl

    try:
        root = ElementTree.fromstring(data)
    except (ParseError, DefusedXmlException, ValueError, LookupError) as exc:
        raise ExtractionError(f"The XML could not be parsed: {exc}") from exc
    kind = name_of(root)
    try:
        if kind in ("Invoice", "CreditNote"):
            method, invoice, rest = "ubl", *ubl.parse(root)
        elif kind == "CrossIndustryInvoice":
            method, invoice, rest = "cii", *cii.parse(root)
        else:
            raise ExtractionError(f"Expected an e-invoice in UBL or CII, found <{kind}>.")
    except (ArithmeticError, ValueError) as exc:
        raise ExtractionError(f"The e-invoice contains an invalid value: {exc}") from exc
    return ExtractedDocument(invoice=invoice, method=method, raw_text=_words(root), warnings=_warnings(invoice, rest))


def _warnings(invoice: Invoice, rest: Rest) -> list[str]:
    """What the checks cannot see in the invoice, because it has no field there."""
    found, code = [], rest.type_code
    if code and code not in CREDIT_NOTES | ORDINARY:
        found.append(f"The e-invoice is marked as {SPECIAL.get(code, f'type {code}, which is no ordinary invoice')}. Find out whether it has to be paid.")
    if rest.prepaid:
        found.append(
            f"The invoice says that {fmt(rest.prepaid)} was paid in advance. Down payments are not calculated here,"
            " so check how much is still open."
        )
    if rest.payable is not None and invoice.gross_total is not None:
        expected = invoice.gross_total - (rest.prepaid or 0) + (rest.rounding or 0)
        if abs(rest.payable - expected) > CENTS:
            found.append(f"The invoice asks for {fmt(rest.payable)}, but its total is {fmt(expected)}.")
    return found
