"""Pair the invoice with a vendor, purchase orders and order lines. No judgement happens here."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from decimal import Decimal

from rapidfuzz import fuzz

from .config import MatchingConfig
from .models import Invoice, InvoiceLine, LineMatch, POLine, PurchaseOrder, Vendor
from .normalize import compact

_LEGAL_SUFFIXES = re.compile(
    r"\b(gmbh|co|kg|ag|se|ltd|limited|plc|llc|inc|corp|corporation|bv|nv|sarl|sas|srl|spa|ab|as|oy|aps|company)\b"
)


def clean_name(value: str | None) -> str:
    text = re.sub(r"[^\w\s]", " ", (value or "").casefold().replace(".", ""))
    return " ".join(_LEGAL_SUFFIXES.sub(" ", text).split())


def names_match(left: str | None, right: str | None, threshold: float = 90) -> bool:
    a, b = clean_name(left), clean_name(right)
    return bool(a and b) and fuzz.token_sort_ratio(a, b) >= threshold


_FORMS = {"limited": "ltd", "corporation": "corp", "company": "co"}


def same_legal_entity(left: str | None, right: str | None) -> bool:
    """Same name and, if both show one, the same legal form: "X GmbH" and "X AG" are two companies."""

    def forms(name: str | None) -> set[str]:
        found = _LEGAL_SUFFIXES.findall(re.sub(r"[^\w\s]", " ", (name or "").casefold().replace(".", "")))
        return {_FORMS.get(x, x) for x in found}

    a, b = forms(left), forms(right)
    return names_match(left, right) and (not a or not b or a == b)


def find_vendor(invoice: Invoice, vendors: Iterable[Vendor]) -> tuple[Vendor | None, str]:
    """Tax ID is the strongest evidence, then name. A bank account alone never identifies a vendor."""
    vendors = list(vendors)
    tax_id = compact(invoice.vendor_tax_id)
    if tax_id:
        for vendor in vendors:
            if compact(vendor.tax_id) == tax_id:
                return vendor, "tax ID"
    scored = [
        (
            max(
                fuzz.token_sort_ratio(clean_name(invoice.vendor_name), clean_name(n))
                for n in [v.name, *v.aliases]
            ),
            v,
        )
        for v in vendors
        if clean_name(invoice.vendor_name)
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    if scored and scored[0][0] >= 90 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 3):
        return scored[0][1], "name"
    return None, "none"


def same_business(vendor: Vendor, vendors: Iterable[Vendor]) -> list[Vendor]:
    """Other vendor numbers with the same tax ID. A shared bank account proves nothing: factoring banks have many clients."""
    tax_id = compact(vendor.tax_id)
    return [v for v in vendors if tax_id and v.vendor_id != vendor.vendor_id and compact(v.tax_id) == tax_id]


# Common spellings and the UN/ECE codes used in e-invoices. `unit_aliases` in company.yaml adds to these.
UNIT_ALIASES = {
    "ea": ["each", "pc", "pcs", "piece", "pieces", "unit", "units", "c62", "h87", "stk"],
    "kg": ["kgm", "kgs", "kilogram", "kilograms"],
    "t": ["tne", "tonne", "tonnes"],
    "m": ["mtr", "metre", "metres", "meter", "meters"],
    "l": ["ltr", "litre", "litres", "liter", "liters"],
    "h": ["hur", "hr", "hrs", "hour", "hours"],
    "day": ["days", "d"],
    "month": ["mon", "months", "mo"],
    "box": ["bx", "boxes"],
    "pack": ["pk", "packs", "pkt"],
    "case": ["cs", "cases", "ctn", "carton"],
    "pallet": ["pf", "plt", "pallets"],
}


class Units:
    def __init__(self, config: MatchingConfig) -> None:
        self._alias = {}
        for unit, aliases in [*UNIT_ALIASES.items(), *config.unit_aliases.items()]:
            for alias in [unit, *aliases]:
                self._alias[alias.strip().casefold()] = unit.strip().casefold()
        self._conversions = config.unit_conversions

    def canonical(self, unit: str | None) -> str | None:
        if not unit or not unit.strip():
            return None
        key = unit.strip().casefold().rstrip(".")
        return self._alias.get(key, key)

    def factor(self, source: str | None, target: str | None, skus: set[str]) -> Decimal | None:
        """How many target units are in one source unit. None if unknown."""
        a, b = self.canonical(source), self.canonical(target)
        if a is None or b is None or a == b:
            return Decimal(1)
        for specific in (True, False):  # an item-specific pack size beats the general rule
            for conversion in self._conversions:
                if specific != (conversion.sku is not None):
                    continue
                if specific and compact(conversion.sku) not in skus:
                    continue
                x, y = self.canonical(conversion.from_unit), self.canonical(conversion.to_unit)
                if (x, y) == (a, b):
                    return conversion.factor
                if (x, y) == (b, a):
                    return 1 / conversion.factor
        return None


def _numbers(text: str) -> Counter[str]:
    return Counter(re.findall(r"\d+(?:[.,]\d+)?", text))


def _another_size(ours: str, theirs: str) -> bool:
    """Each names a number that the other does not, such as "M8x40" and "M8x50"."""
    a, b = _numbers(ours.replace(",", ".")), _numbers(theirs.replace(",", "."))
    return bool(a - b and b - a)


def _another_item(sku: str | None, po_line: POLine) -> bool:
    """The item numbers disagree. A vendor's own number that is not on file proves nothing, unless it looks like ours."""

    def shape(value: str) -> str:
        return re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", value))

    ours, given = compact(po_line.sku), compact(sku)
    if not given or not ours or given in skus_of(po_line):
        return False
    return po_line.vendor_sku is not None or shape(given) == shape(ours)


def score_line(line: InvoiceLine, po_line: POLine, po_number: str) -> tuple[float, str]:
    if line.po_line is not None and line.po_line == po_line.line_no:
        same_order = line.po_number is None or compact(line.po_number) == compact(po_number)
        if (
            same_order
            and fuzz.token_set_ratio(line.description.casefold(), po_line.description.casefold()) >= 50
        ):
            if _another_size(line.description, po_line.description) or _another_item(line.sku, po_line):
                return 80, "order line reference, but the item differs"
            return 100, "order line reference"
    sku = compact(line.sku)
    order_skus = skus_of(po_line)
    a, b = line.description.casefold(), po_line.description.casefold()
    if sku and sku in order_skus:
        if _another_size(a, b):
            return 80, "item number, but the description differs"  # another size under the ordered number
        return 99, "item number"
    score = 0.5 * fuzz.token_sort_ratio(a, b) + 0.5 * fuzz.token_set_ratio(a, b)
    if _numbers(a) != _numbers(b):
        score -= 25  # "M8x40" and "M8x50" read alike but are different parts
    if sku and order_skus:
        score = min(score, 80)  # item numbers disagree: never accept without a person
    return max(score, 0), "description"


def skus_of(po_line: POLine) -> set[str]:
    return {compact(s) for s in (po_line.sku, po_line.vendor_sku) if s}


def pair(line: InvoiceLine, order: PurchaseOrder, po_line: POLine, score: float, method: str, units: Units) -> LineMatch:
    """The invoice line next to its order line, in the unit of the order."""
    factor = units.factor(line.unit, po_line.unit, skus_of(po_line) | ({compact(line.sku)} if line.sku else set()))
    return LineMatch(
        invoice_line=line.line_no,
        po_number=order.po_number,
        po_line=po_line.line_no,
        score=round(score, 1),
        method=method,
        quantity_in_po_unit=None if factor is None else line.quantity * factor,
        price_in_po_unit=None if factor is None else line.unit_price / factor,
        ordered=po_line.quantity,
        po_unit=po_line.unit,
        po_price=po_line.unit_price,
    )


def match_lines(
    invoice: Invoice, orders: list[PurchaseOrder], config: MatchingConfig, units: Units
) -> list[LineMatch]:
    """Give each invoice line its best order line, best pairs first.

    An order line may take several invoice lines (split deliveries), but a line that has not been
    used yet is preferred when scores are equal.
    """
    candidates = []
    for line in invoice.lines:
        for order in orders:
            for po_line in order.lines:
                score, method = score_line(line, po_line, order.po_number)
                if score >= config.min_score:
                    closeness = abs(line.unit_price - po_line.unit_price)
                    candidates.append((-score, closeness, line.line_no, order, po_line, method))
    candidates.sort(key=lambda c: (c[0], c[1], c[2], c[3].po_number, c[4].line_no))

    chosen: dict[int, tuple] = {}
    used: set[tuple[str, int]] = set()
    for first_pass in (True, False):
        for candidate in candidates:
            _, _, line_no, order, po_line, _ = candidate
            key = (order.po_number, po_line.line_no)
            if line_no in chosen or (first_pass and key in used):
                continue
            better = max((-c[0] for c in candidates if c[2] == line_no), default=0)
            if first_pass and -candidate[0] < better:
                continue  # do not push a line onto a worse match only because the best is taken
            chosen[line_no] = candidate
            used.add(key)

    matches = []
    for line in invoice.lines:
        candidate = chosen.get(line.line_no)
        if candidate is None:
            matches.append(LineMatch(invoice_line=line.line_no))
            continue
        score, _, _, order, po_line, method = candidate
        matches.append(pair(line, order, po_line, -score, method, units))
    return matches


def suggest_order(
    invoice: Invoice, orders: list[PurchaseOrder], config: MatchingConfig, units: Units
) -> PurchaseOrder | None:
    """For an invoice without a PO number: the one open order that fits every line, if there is one.

    If several orders contain the same items, the one with exactly the invoiced quantities is meant.
    """
    fitting = []
    for order in orders:
        matches = match_lines(invoice, [order], config, units)
        if matches and all(m.score >= config.auto_score for m in matches):
            fitting.append(order)
    if len(fitting) > 1:
        fitting = [o for o in fitting if _same_quantities(o, match_lines(invoice, [o], config, units))]
    return fitting[0] if len(fitting) == 1 else None


def _same_quantities(order: PurchaseOrder, matches: list[LineMatch]) -> bool:
    billed: dict[int, Decimal] = {}
    for match in matches:
        if match.quantity_in_po_unit is None:
            return False
        billed[match.po_line] = billed.get(match.po_line, Decimal(0)) + match.quantity_in_po_unit
    return billed == {line.line_no: line.quantity for line in order.lines}
