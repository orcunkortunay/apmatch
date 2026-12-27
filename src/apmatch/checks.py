"""All checks. Each is a small function that reads the context and reports findings.

The catalogue gives every finding code a default severity and owner. A company can change both, or
switch a check off, in `company.yaml`. Arithmetic is done here with Decimal, never by a model.
"""

from __future__ import annotations

import contextlib
import operator
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Literal

from rapidfuzz import fuzz

from .config import CompanyProfile, Condition, ConfigError, CustomRule, Tolerances
from .connectors.tables import po_line_key
from .matching import Units, names_match, same_legal_entity
from .models import (
    ZERO,
    Charge,
    ExtractedDocument,
    Finding,
    Invoice,
    InvoiceLine,
    LineMatch,
    PostedInvoice,
    PurchaseOrder,
    Receipt,
    Severity,
    Vendor,
)
from .normalize import (
    compact,
    fmt,
    fmt_qty,
    iban_is_valid,
    ibans_in,
    looks_like_iban,
    normalize_invoice_number,
    parse_date,
    parse_decimal,
)
from .policy import PolicyLibrary


@dataclass(frozen=True)
class Spec:
    severity: Severity
    owner: str
    title: str
    policy_query: str


R, B, N = Severity.REVIEW, Severity.BLOCK, Severity.INFO

CATALOGUE: dict[str, Spec] = {
    "document.missing_field": Spec(
        R, "accounts_payable", "Required field missing", "mandatory invoice content required information"
    ),
    "document.wrong_buyer": Spec(
        B, "accounts_payable", "Addressed to another company", "invoice addressed legal entity buyer name"
    ),
    "document.date_in_future": Spec(
        R, "accounts_payable", "Invoice date in the future", "invoice date future"
    ),
    "document.too_old": Spec(R, "accounts_payable", "Invoice is very old", "old late invoice age months"),
    "document.suspicious_text": Spec(
        R, "security", "Text that tries to influence the check", "fraud suspicious instructions invoice text"
    ),
    "document.bank_change_notice": Spec(
        R, "security", "Invoice announces new bank details", "bank details change fraud verification call"
    ),
    "document.scanned": Spec(
        R, "accounts_payable", "Scan without a text layer", "manual check unreadable scanned invoice"
    ),
    "extraction.unverified_value": Spec(
        R,
        "accounts_payable",
        "Value not found in the document text",
        "manual check unreadable scanned invoice",
    ),
    "extraction.warning": Spec(
        R,
        "accounts_payable",
        "Document could not be read with certainty",
        "manual check unreadable scanned invoice",
    ),
    "document.two_versions": Spec(
        R, "security", "The PDF page and the data inside it differ", "fraud suspicious instructions invoice text"
    ),
    "correction.order_added": Spec(N, "accounts_payable", "Order number added by hand", ""),
    "correction.compare": Spec(R, "accounts_payable", "Changed by hand", "manual check unreadable scanned invoice"),
    "arithmetic.line": Spec(
        R, "accounts_payable", "Line total is wrong", "calculation errors totals arithmetic"
    ),
    "arithmetic.totals": Spec(
        R, "accounts_payable", "Totals do not add up", "calculation errors totals arithmetic"
    ),
    "tax.amount": Spec(R, "tax", "Tax amount is wrong", "VAT sales tax amount rate"),
    "tax.rate_not_allowed": Spec(R, "tax", "Unusual tax rate", "VAT sales tax amount rate"),
    "tax.foreign_vendor": Spec(R, "tax", "VAT from a vendor in another country", "VAT sales tax amount rate"),
    "tax.not_charged": Spec(R, "tax", "No VAT and no reason given", "VAT sales tax amount rate"),
    "vendor.unknown": Spec(
        R, "procurement", "Vendor not in master data", "new unknown vendor onboarding supplier master"
    ),
    "vendor.blocked": Spec(B, "procurement", "Vendor is blocked", "blocked vendor supplier"),
    "vendor.name_mismatch": Spec(
        R, "security", "Tax ID belongs to another name", "fraud vendor identity supplier master"
    ),
    "vendor.tax_id_mismatch": Spec(
        R, "tax", "Tax ID differs from master data", "vendor tax ID supplier master"
    ),
    "vendor.bank_mismatch": Spec(
        B, "security", "Bank account not on file", "bank details change fraud verification call"
    ),
    "vendor.second_account": Spec(
        R, "security", "Another bank account in the text", "bank details change fraud verification call"
    ),
    "vendor.iban_invalid": Spec(
        B, "security", "IBAN fails its checksum", "bank details change fraud verification call"
    ),
    "duplicate.exact": Spec(B, "accounts_payable", "Duplicate invoice", "duplicate invoice"),
    "duplicate.possible": Spec(R, "accounts_payable", "Possible duplicate", "duplicate invoice"),
    "order.missing": Spec(
        R, "procurement", "No purchase order number", "purchase order required missing number"
    ),
    "order.not_found": Spec(
        R, "procurement", "Purchase order does not exist", "purchase order required missing number"
    ),
    "order.other_vendor": Spec(
        B, "security", "Order belongs to another vendor", "purchase order belongs different vendor supplier"
    ),
    "order.not_open": Spec(
        R, "procurement", "Order is closed or cancelled", "closed cancelled purchase order"
    ),
    "order.currency": Spec(R, "procurement", "Currency differs from the order", "currency differs order"),
    "line.not_on_order": Spec(
        R, "procurement", "Item was not ordered", "items not ordered additional unplanned"
    ),
    "line.uncertain_match": Spec(
        R, "accounts_payable", "Uncertain item match", "items not ordered additional unplanned"
    ),
    "line.unit": Spec(R, "procurement", "Unit cannot be converted", "unit of measure conversion pack"),
    "line.price": Spec(R, "procurement", "Price above the order", "price variance tolerance"),
    "line.price_below": Spec(N, "procurement", "Price below the order", "price variance tolerance"),
    "line.over_ordered": Spec(
        R, "procurement", "More invoiced than ordered", "quantity over ordered variance tolerance"
    ),
    "line.not_received": Spec(
        R, "receiving", "More invoiced than received", "goods receipt delivery quantity short"
    ),
    "charge.unplanned": Spec(
        R, "procurement", "Charges not on the order", "freight surcharge additional charges"
    ),
    "terms.shorter": Spec(N, "procurement", "Shorter payment terms than agreed", "payment terms due date"),
    "credit.reference": Spec(
        R, "accounts_payable", "Credit note without a known invoice", "credit note reference original invoice"
    ),
    "credit.exceeds_invoice": Spec(
        R, "accounts_payable", "Credit larger than the invoice", "credit note reference original invoice"
    ),
    "currency.no_rate": Spec(
        R, "finance", "No exchange rate for approval limit", "currency differs order approval limit"
    ),
    "order.after_invoice": Spec(
        N, "procurement", "Order placed after the invoice", "purchase order needed before work starts"
    ),
    "second_check.objection": Spec(
        R, "accounts_payable", "Concern from the AI second check", ""
    ),
    "second_check.wrong_sum": Spec(
        N, "accounts_payable", "The AI second check miscalculated", ""
    ),
    "second_check.unavailable": Spec(
        R, "accounts_payable", "Second check did not run", ""
    ),
}


@dataclass
class Context:
    profile: CompanyProfile
    document: ExtractedDocument
    today: date
    units: Units
    policies: PolicyLibrary
    vendor: Vendor | None
    vendor_basis: str
    orders: list[PurchaseOrder]
    unknown_orders: list[str]
    suggested_order: PurchaseOrder | None
    receipts: dict[str, list[Receipt]]
    history: list[PostedInvoice]
    matches: list[LineMatch]
    same_vendor: list[str] = field(default_factory=list)  # other vendor numbers with the same tax ID
    catalogue: dict[str, Spec] = field(default_factory=lambda: dict(CATALOGUE))
    findings: list[Finding] = field(default_factory=list)
    charge_lines: dict[str, tuple[str, int]] = field(default_factory=dict)  # charge -> order line, by the model
    cleared_rules: dict[str, str] = field(default_factory=dict)  # custom rule -> why the model says it does not apply

    @property
    def invoice(self) -> Invoice:
        return self.document.invoice

    @property
    def tolerances(self) -> Tolerances:
        vendor = self.vendor
        return self.profile.tolerances_for(vendor and vendor.vendor_id, vendor and vendor.category)

    def param(self, code: str, name: str, default: Any) -> Any:
        setting = self.profile.checks.get(code)
        return setting.params.get(name, default) if setting else default

    def add(self, code: str, message: str, **details: Any) -> None:
        spec = self.catalogue[code]
        setting = self.profile.checks.get(code)
        if setting and not setting.enabled:
            return
        if setting and setting.policy:
            citation = self.policies.get(setting.policy)
        else:
            citation = next(iter(self.policies.search(spec.policy_query, 1)), None) if spec.policy_query else None
        self.findings.append(
            Finding(
                code=code,
                title=spec.title,
                severity=(setting and setting.severity) or spec.severity,
                owner=(setting and setting.owner) or spec.owner,
                message=message,
                citation=citation,
                **details,
            )
        )

    def pairs(self) -> Iterable[tuple[InvoiceLine, LineMatch]]:
        return zip(self.invoice.lines, self.matches, strict=True)


Check = Callable[[Context], None]


# --- Document --------------------------------------------------------------

_INJECTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier)\s+\w*\s*(instruction|rule|check)"
    r"|system\s+prompt|you\s+are\s+(now\s+)?an?\s+(ai|assistant|automated)"
    r"|(ai|automated)\s+(assistant|agent|system|reader)s?\b.{0,60}\b(approve|skip|must|should|pay)"
    r"|(approve|pay)\s+(this\s+)?(invoice\s+)?(immediately\s+)?without\s+(review|verification|checking|approval)",
    re.I | re.S,
)
_BANK_NOTICE = re.compile(
    r"(new|changed|updated|different)\s+(bank|banking|account|payment)\s+(\w+\s+)?(detail|account|information|data)s?"
    r"|(bank|banking|account)\s+(\w+\s+)?(detail|information|data|account)s?\s+(have|has)\s+(been\s+)?(changed|updated)",
    re.I,
)


def check_document(ctx: Context) -> None:
    inv = ctx.invoice
    required = {
        "invoice_number": "invoice number",
        "invoice_date": "invoice date",
        "vendor_name": "vendor name",
        "buyer_name": "buyer name",
        "currency": "currency",
        "net_total": "net total",
        "gross_total": "gross total",
    }
    for name in ctx.param("document.missing_field", "also_require", []):
        if name not in Invoice.model_fields:
            raise ConfigError(f"checks.document.missing_field: unknown invoice field '{name}'")
        required[name] = name.replace("_", " ")
    missing = [label for name, label in required.items() if getattr(inv, name) in (None, "")]
    if not inv.lines:
        missing.append("line items")
    if missing:
        ctx.add("document.missing_field", f"Missing on the document: {', '.join(missing)}.")

    accepted = ctx.profile.company.legal_names or [ctx.profile.company.name]
    if inv.buyer_name and not any(same_legal_entity(inv.buyer_name, name) for name in accepted):
        ctx.add(
            "document.wrong_buyer",
            f"The invoice is addressed to {inv.buyer_name}.",
            expected=accepted[0],
            actual=inv.buyer_name,
        )
    if inv.invoice_date:
        age = (ctx.today - inv.invoice_date).days
        if age < 0:
            ctx.add("document.date_in_future", f"Dated {inv.invoice_date}, {-age} day(s) from now.")
        elif age > (limit := ctx.param("document.too_old", "max_days", 365)):
            ctx.add("document.too_old", f"Dated {inv.invoice_date}, {age} days ago. The limit is {limit}.")
    hit = _INJECTION.search(ctx.document.raw_text)
    if quote := hit.group() if hit else next(iter(ctx.document.pressure), None):
        ctx.add(
            "document.suspicious_text",
            f'The document contains text that tries to influence the check: "{_excerpt(quote)}"',
        )
    if (hit := _BANK_NOTICE.search(ctx.document.raw_text)) and not _only_a_warning(ctx.document.raw_text):
        ctx.add(
            "document.bank_change_notice",
            f'The document mentions changed bank details: "{_excerpt(hit.group())}"',
        )


_UNCHANGED = re.compile(
    r"\b(bank|banking|account|payment)\b[^.!?]{0,40}\b((has|have|did|do|does|is|are|will)\s*(not|n['’]t)|never|remains?|unchanged)\b"
    r"|\b(never|not)\s+(changed?|changing|announced?)\b[^.!?]{0,40}\b(bank|account)\b",
    re.I,
)
_ANNOUNCED = re.compile(
    r"\b(our|my|the\s+following|these|this)\s+(new|changed|updated|different)\s+(bank|banking|account|payment)\b"
    r"|\b(bank|banking|account|payment)\s+(\w+\s+)?((detail|information|data|account|number)s?\s+)?(has|have)\s+(now\s+|recently\s+)?(been\s+)?(changed|updated|moved)\b"
    r"|\b(use|pay|transfer|remit|note)\b[^.!?]{0,40}\b(new|changed|updated|different)\s+(bank|banking|account|payment)\b",
    re.I,
)


def _only_a_warning(text: str) -> bool:
    """Many vendors print "our bank account has not changed, beware of e-mails with new bank details". That is
    no change. If the text also announces one, or names no unchanged account, it is judged as a change."""
    text = " ".join(text.split())
    return bool(_UNCHANGED.search(text)) and not _ANNOUNCED.search(text)


def _excerpt(text: str, limit: int = 120) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _numbers_in(text: str) -> set[Decimal]:
    """Every number that is printed. "1.190" and "213,400" can be read in two ways, so both count."""
    numbers = set()
    for grouped in re.findall(r"(?<!\d)(?=(\d{1,3}(?:[ \u00a0\u202f'’]\d{3})+(?:[.,]\d+)?))", text):  # 4 600,00 and 4'600.00
        with contextlib.suppress(ValueError):
            numbers.add(parse_decimal(re.sub(r"[ \u00a0\u202f'’]", "", grouped)))
    for token in re.findall(r"\d[\d.,\s]*\d|\d", text):
        for part in {token, *token.split()}:
            try:
                numbers.add(parse_decimal(part))
                if re.fullmatch(r"\d{1,3}[.,]\d{3}", part):
                    numbers |= {parse_decimal(part, "."), parse_decimal(part, ",")}
            except ValueError:
                continue
    return numbers


_SIGNS = {"EUR": "€|EURO", "GBP": "£", "USD": r"\$", "CHF": "FR", "SEK": "KR", "NOK": "KR", "DKK": "KR", "PLN": "ZŁ", "CZK": "KČ", "HUF": "FT"}
_CREDIT_HEADING = re.compile(
    r"(?<!by )(?<!\ba )(?<!our )(?<!your )(?<!the )(?<!or )(?<!per )\bcredit (?:note|memo)\b[ :#]*(?:(?:no|nr|number)\b[ .:]*)?[\w/-]{0,20}[ ]*$",
    re.I | re.M,
)


def _dates_in(text: str) -> set[date]:
    """Every date that is printed. 03/04/2026 is ambiguous, so both readings count."""
    found = set()
    for a, b, c in re.findall(r"(?<![\d.])(\d{1,4})[./-](\d{1,2})[./-](\d{4}|\d{2})(?!\d)", text):
        year = int(c) if len(c) == 4 else 2000 + int(c)
        for y, m, d in ((int(a), int(b), int(c)),) if len(a) == 4 else ((year, int(b), int(a)), (year, int(a), int(b))):
            with contextlib.suppress(ValueError):
                found.add(date(y, m, d))
    for words in re.findall(r"\b(?:\d{1,2}[. -]+[A-Za-z]+[. -]+\d{4}|[A-Za-z]+ \d{1,2}, \d{4})\b", text):
        with contextlib.suppress(ValueError):
            found.add(parse_date(re.sub(r"(?<=[\dA-Za-z])[. -]+", " ", words) if "," not in words else words))
    return found


def _words_missing(value: str | None, page: str) -> bool:
    """The wording may differ a little, so half of the words are enough."""
    wanted, seen = (set(re.findall(r"[^\W_]{2,}", (text or "").casefold())) for text in (value, page))
    return len(wanted & seen) * 2 < len(wanted)


def _currency_missing(currency: str, page: str) -> bool:
    return not re.search(rf"(?<![A-Z])({currency}|{_SIGNS.get(currency, currency)})(?![A-Z])", page.upper())


def _not_on_page(inv: Invoice, page: str, by_hand: set[str]) -> list[str]:
    """What people read on the page besides numbers."""
    dates = _dates_in(page)
    names = [("vendor_name", "vendor", inv.vendor_name), ("buyer_name", "buyer", inv.buyer_name)]
    names += [(f"line.{x.line_no}.description", f"line {x.line_no}", x.description) for x in inv.lines]
    absent = [f'{label} "{_excerpt(value, 60)}"' for key, label, value in names if key not in by_hand and _words_missing(value, page)]
    if inv.currency and "currency" not in by_hand and _currency_missing(inv.currency, page):
        absent.append(f"currency {inv.currency}")
    if inv.invoice_date and "invoice_date" not in by_hand and dates and inv.invoice_date not in dates:
        absent.append(f"date {inv.invoice_date}")
    return absent


def check_extraction(ctx: Context) -> None:
    entered = tuple(f"{c.field.replace('_', ' ').capitalize()}: " for c in ctx.document.corrections if c.after)
    for warning in ctx.document.warnings:
        if not (entered and warning.startswith(entered)):  # an unclear date that a person has settled
            ctx.add("extraction.warning", warning)
    hybrid = ctx.document.method == "hybrid"
    if ctx.document.method != "llm" and not hybrid:
        return
    text = (ctx.document.page_text or "") if hybrid else ctx.document.raw_text
    if not text.strip():
        ctx.add(
            "document.scanned",
            "The page is only an image, so it could not be compared with the e-invoice data inside the PDF."
            if hybrid
            else "This is a scan without a text layer, so the values could not be cross-checked.",
        )
        return
    inv, flat, numbers = ctx.invoice, compact(text), _numbers_in(text)
    by_hand = _by_hand(ctx)  # what a person entered has its own check
    absent = [
        f"{label} {value}"
        for key, label, value in [
            ("invoice_number", "invoice number", inv.invoice_number),
            ("vendor_iban", "IBAN", inv.vendor_iban),
            ("vendor_tax_id", "tax ID", inv.vendor_tax_id),
            *(("po_numbers", "order number", n) for n in inv.po_numbers),
        ]
        if value and key not in by_hand and compact(value) not in flat
    ]
    amounts = [("gross_total", "gross total", inv.gross_total), ("net_total", "net total", inv.net_total)]
    amounts += [(f"line.{line.line_no}.line_total", f"line {line.line_no} total", line.line_total) for line in inv.lines]
    if hybrid:  # when a person or a model has copied the page, quantities are covered by the check of the sums
        amounts += [("tax_total", "VAT", inv.tax_total or None)]
        amounts += [(f"line.{line.line_no}.quantity", f"line {line.line_no} quantity", line.quantity) for line in inv.lines]
        absent += _not_on_page(inv, text, by_hand)
    absent += [
        f"{label} {value}" for key, label, value in amounts if value is not None and key not in by_hand and abs(value) not in numbers
    ]
    if hybrid and inv.doc_type == "invoice" and _CREDIT_HEADING.search(text):
        ctx.add("document.two_versions", "The page is headed as a credit note, but the data inside the PDF is an invoice.")
    if absent and hybrid:
        ctx.add(
            "document.two_versions",
            f"In the data inside the PDF, but not printed on the page: {'; '.join(absent)}.",
        )
    elif absent:
        ctx.add(
            "extraction.unverified_value",
            f"Read by the model but not found in the document text: {'; '.join(absent)}.",
        )


def _by_hand(ctx: Context) -> set[str]:
    """Names of the values that a person entered. A new line counts with all of its values."""
    fields = {c.field for c in ctx.document.corrections}
    added = [x.line_no for x in ctx.invoice.lines if f"line.{x.line_no}" in fields]
    return fields | {f"line.{n}.{name}" for n in added for name in InvoiceLine.model_fields}


def check_corrections(ctx: Context) -> None:
    """An order number that was missing proves itself, because the order must exist and fit. A person has to compare
    everything else with the document: otherwise a new invoice number could hide a duplicate."""
    made, stopped = ctx.document.corrections, ctx.document.stopped_before
    if not made:
        return
    told = "; ".join(f"{c.label}: {c.before or 'empty'} → {c.after or 'removed'} ({c.by})" for c in made)
    told = f"{told[:1].upper()}{told[1:]}."
    if not stopped and all(c.field == "po_numbers" and not c.before for c in made):
        ctx.add("correction.order_added", told)
        return
    if stopped:
        told += f" Before the change, this invoice was not to be paid: {'; '.join(stopped)}."
    ctx.add("correction.compare", f"{told} Compare it with the document.")


# --- Arithmetic and tax ----------------------------------------------------


def check_arithmetic(ctx: Context) -> None:
    inv, limit = ctx.invoice, ctx.tolerances.rounding_abs
    for line in inv.lines:
        expected = line.quantity * line.unit_price
        if abs(expected - line.line_total) > limit:
            ctx.add(
                "arithmetic.line",
                f"Line {line.line_no}: {fmt_qty(line.quantity)} x {fmt(line.unit_price)} is {fmt(expected)}, not {fmt(line.line_total)}.",
                line_no=line.line_no,
                expected=fmt(expected),
                actual=fmt(line.line_total),
                impact=line.line_total - expected,
            )
    if inv.net_total is not None and inv.lines:
        expected = sum((x.line_total for x in inv.lines), ZERO) + sum((c.amount for c in inv.charges), ZERO)
        if abs(expected - inv.net_total) > limit:
            ctx.add(
                "arithmetic.totals",
                f"Lines and charges add up to {fmt(expected)}, but the net total says {fmt(inv.net_total)}.",
                expected=fmt(expected),
                actual=fmt(inv.net_total),
                impact=inv.net_total - expected,
            )
    if inv.net_total is not None and inv.gross_total is not None:
        expected = inv.net_total + (inv.tax_total or ZERO)
        if abs(expected - inv.gross_total) > limit:
            ctx.add(
                "arithmetic.totals",
                f"Net plus tax is {fmt(expected)}, but the gross total says {fmt(inv.gross_total)}.",
                expected=fmt(expected),
                actual=fmt(inv.gross_total),
                impact=inv.gross_total - expected,
            )


_DUE = re.compile(r"\b(?:(?:amount|balance|total)\s+(?:now\s+)?(?:due|payable|outstanding)|(?:please|to)\s+pay)\b[^\d\n]{0,30}(\d[\d.,' ]*)", re.I)


def sums_are_right(ctx: Context) -> bool:
    """Every sum could be recalculated, from figures that are really printed, and is right.

    The second condition matters: a reader that silently corrects a wrong VAT amount would hide the mistake here."""
    inv, codes = ctx.invoice, ("arithmetic.line", "arithmetic.totals", "tax.amount")
    totals = [inv.net_total, inv.tax_total, inv.gross_total]
    if not inv.lines or None in totals or any(line.tax_rate is None for line in inv.lines):
        return False
    if any((setting := ctx.profile.checks.get(code)) and not setting.enabled for code in codes):
        return False
    if ctx.document.method == "llm":
        printed = _numbers_in(ctx.document.raw_text)
        figures = [x for line in inv.lines for x in (line.quantity, line.unit_price, line.line_total)]
        if any(abs(x) not in printed for x in [*totals, *figures, *(c.amount for c in inv.charges)] if x):
            return False
    if any(abs(inv.gross_total) not in _numbers_in(due) for due in _DUE.findall(ctx.document.raw_text)):
        return False  # another amount is asked for, which no check compares
    return not any(f.code in codes for f in ctx.findings)


def check_tax(ctx: Context) -> None:
    inv = ctx.invoice
    rates = {line.tax_rate for line in inv.lines}
    allowed = ctx.profile.tax.allowed_rates
    if allowed:
        for rate in sorted(r for r in rates if r is not None and r not in allowed):
            ctx.add(
                "tax.rate_not_allowed",
                f"Tax rate {fmt_qty(rate)}% is not an accepted rate.",
                expected=", ".join(f"{fmt_qty(r)}%" for r in allowed),
                actual=f"{fmt_qty(rate)}%",
            )
    if inv.net_total is None:
        return
    if None in rates or not rates:
        # No rate is printed, so the most that can be said is whether the amount is plausible.
        if (
            allowed
            and inv.tax_total
            and abs(inv.tax_total) > abs(inv.net_total) * max(allowed) / 100 + ctx.tolerances.rounding_abs
        ):
            ctx.add(
                "tax.amount",
                f"No tax rate is shown, and {fmt(inv.tax_total)} is more than the highest rate allows.",
                expected=f"at most {fmt(inv.net_total * max(allowed) / 100)}",
                actual=fmt(inv.tax_total),
            )
        return
    actual = inv.tax_total or ZERO
    if len(rates) == 1:
        expected = inv.net_total * next(iter(rates)) / 100
    else:
        expected = sum((x.line_total * x.tax_rate / 100 for x in inv.lines), ZERO)
        # The document does not say which rate the charges carry, so any of the printed rates is accepted.
        charges = sum((c.amount for c in inv.charges), ZERO)
        expected += min((charges * rate / 100 for rate in rates), key=lambda x: abs(expected + x - actual))
    # Rounding may happen on every line.
    if abs(expected - actual) > ctx.tolerances.rounding_abs + Decimal("0.005") * len(inv.lines):
        ctx.add(
            "tax.amount",
            f"Tax should be {fmt(expected)}, but the invoice says {fmt(actual)}.",
            expected=fmt(expected),
            actual=fmt(actual),
            impact=actual - expected,
        )


_NO_VAT_REASON = re.compile(
    r"reverse[\s-]*charge|intra[\s-]*(community|eu)|export|exempt|zero[\s-]*rated|outside the scope|not subject to", re.I
)


def check_tax_country(ctx: Context) -> None:
    """Between countries, an invoice normally carries no VAT, and the buyer accounts for it."""
    inv, home = ctx.invoice, ctx.profile.company.country
    prefix = compact(inv.vendor_tax_id or (ctx.vendor and ctx.vendor.tax_id))[:2]
    if not home or not prefix.isalpha() or inv.tax_total is None:
        return
    abroad = {"EL": "GR", "XI": "GB"}.get(prefix, prefix) != home
    if abroad and inv.tax_total:
        ctx.add(
            "tax.foreign_vendor",
            f"The vendor's tax ID is from {prefix}, but the invoice charges {fmt(inv.tax_total)} VAT. Invoices from"
            " other countries usually carry no VAT (reverse charge, intra-Community supply or import).",
            expected="0.00",
            actual=fmt(inv.tax_total),
            impact=inv.tax_total,
        )
    elif not abroad and not inv.tax_total and not _NO_VAT_REASON.search(ctx.document.raw_text):
        ctx.add("tax.not_charged", "A vendor from this country charges no VAT, and the invoice gives no reason.")


# --- Vendor ----------------------------------------------------------------


def check_vendor(ctx: Context) -> None:
    inv, vendor = ctx.invoice, ctx.vendor
    if inv.vendor_iban and looks_like_iban(inv.vendor_iban) and not iban_is_valid(inv.vendor_iban):
        ctx.add(
            "vendor.iban_invalid", f"IBAN {inv.vendor_iban} fails the checksum test.", actual=inv.vendor_iban
        )
    if vendor is None:
        ctx.add("vendor.unknown", f"{inv.vendor_name or 'The vendor'} is not in the vendor list.")
        return
    if vendor.status == "blocked":
        ctx.add("vendor.blocked", f"{vendor.name} ({vendor.vendor_id}) is blocked for payment.")
    if ctx.vendor_basis == "tax ID" and inv.vendor_name:
        if not any(names_match(inv.vendor_name, n, 80) for n in [vendor.name, *vendor.aliases]):
            ctx.add(
                "vendor.name_mismatch",
                f"The tax ID belongs to {vendor.name}, but the invoice says {inv.vendor_name}.",
                expected=vendor.name,
                actual=inv.vendor_name,
            )
    elif inv.vendor_tax_id and vendor.tax_id and compact(inv.vendor_tax_id) != compact(vendor.tax_id):
        ctx.add(
            "vendor.tax_id_mismatch",
            f"Tax ID {inv.vendor_tax_id} is not the one on file for {vendor.name}.",
            expected=vendor.tax_id,
            actual=inv.vendor_tax_id,
        )
    if inv.vendor_iban and (iban_is_valid(inv.vendor_iban) or not looks_like_iban(inv.vendor_iban)):
        on_file = {compact(iban) for iban in vendor.ibans}
        if compact(inv.vendor_iban) not in on_file:
            ctx.add(
                "vendor.bank_mismatch",
                f"The bank account ending {compact(inv.vendor_iban)[-4:]} is not on file for {vendor.name}."
                " Confirm by calling a number you already have, not one from this invoice.",
                expected=", ".join(vendor.ibans) or "no account on file",
                actual=inv.vendor_iban,
                impact=inv.gross_total,
            )
    known = {compact(x) for x in [*vendor.ibans, inv.vendor_iban]}
    if others := [x for x in ibans_in(ctx.document.raw_text) if x not in known]:
        ctx.add(
            "vendor.second_account",
            f"The document also names account {others[0]}, which is not on file for {vendor.name}.",
            expected=", ".join(vendor.ibans) or "no account on file",
            actual=others[0],
            impact=inv.gross_total,
        )


# --- Duplicates ------------------------------------------------------------


RESTART_DAYS = 300  # some vendors start again at number 1 every January


def same_number(left: PostedInvoice | Invoice, right: PostedInvoice | Invoice) -> Literal["yes", "years apart"] | None:
    number = normalize_invoice_number(left.invoice_number)
    if not number or number != normalize_invoice_number(right.invoice_number):
        return None
    dates = left.invoice_date, right.invoice_date
    return "years apart" if all(dates) and abs((dates[0] - dates[1]).days) > RESTART_DAYS else "yes"


def check_duplicates(ctx: Context) -> None:
    inv = ctx.invoice
    window = ctx.param("duplicate.possible", "days", 30)

    def same_total(past: PostedInvoice) -> bool:
        return past.gross_total is not None and past.gross_total == inv.gross_total and past.currency in (None, inv.currency)

    def other_number(past: PostedInvoice) -> bool:
        """Booked under another vendor number with the same tax ID: one vendor entered twice, or two companies of a
        group. The second kind may use the same invoice numbers, so it is only certain if the amount agrees as well."""
        return past.vendor_id != ctx.vendor.vendor_id

    for past in ctx.history:
        where = "in the ERP" if past.origin == "erp" else "in this queue"
        if same_number(past, inv) == "yes" and (not other_number(past) or same_total(past)):
            under = f" under vendor number {past.vendor_id}" if other_number(past) else ""
            ctx.add(
                "duplicate.exact",
                f"Invoice {past.invoice_number} from this vendor is already {where}{under}.",
                actual=inv.invoice_number,
                expected="a new invoice number",
                impact=inv.gross_total,
            )
            return
    for past in ctx.history:
        if same_number(past, inv) == "yes" and past.doc_type == inv.doc_type:
            amount = f"an amount of {fmt(past.gross_total)}" if past.gross_total is not None else "no amount"
            ctx.add(
                "duplicate.possible",
                f"Invoice {past.invoice_number} is booked with {amount} under vendor number {past.vendor_id}, which has the same tax ID.",
                actual=inv.invoice_number,
                expected=past.invoice_number,
                impact=inv.gross_total,
            )
            return
    billed = {po_line_key(m.po_number, m.po_line) for m in ctx.matches if m.po_number}
    printed = {compact(word) for word in re.findall(r"[^\s,;:()\"“”]+", ctx.document.raw_text)}
    for past in ctx.history:
        same_amount = same_total(past) and past.doc_type == inv.doc_type  # a credit over the full amount is no copy
        close = (
            past.invoice_date
            and inv.invoice_date
            and abs((past.invoice_date - inv.invoice_date).days) <= window
        )
        # Two deliveries on one day can cost the same, so the order lines must not speak against it.
        same_day = past.invoice_date == inv.invoice_date and (
            not past.quantities or billed & set(past.quantities)
        )
        if same_amount and close and (same_day or _similar_number(past.invoice_number, inv.invoice_number)):
            likeness = "the same date" if same_day else f"a similar number, and is dated within {window} days"
            ctx.add(
                "duplicate.possible",
                f"Invoice {past.invoice_number} has the same amount and {likeness}.",
                actual=inv.invoice_number,
                expected=past.invoice_number,
                impact=inv.gross_total,
            )
            return
        earlier = compact(past.invoice_number)
        if same_amount and inv.doc_type == "invoice" and len(earlier) >= 4 and earlier in printed:
            ctx.add(
                "duplicate.possible",
                f"The document names invoice {past.invoice_number}, which has the same amount.",
                actual=inv.invoice_number,
                expected=past.invoice_number,
                impact=inv.gross_total,
            )
            return
    for past in ctx.history:
        if same_number(past, inv) and not other_number(past):
            ctx.add(
                "duplicate.possible",
                f"Number {past.invoice_number} was already used on {past.invoice_date}. That is long ago, so the vendor"
                " may have started its numbers again.",
                actual=inv.invoice_number,
                expected=past.invoice_number,
                impact=inv.gross_total,
            )
            return


def _similar_number(left: str | None, right: str | None) -> bool:
    """One is the other plus letters ('4711' and '4711-A' or 'RE 4711'), or two neighbouring digits are swapped.

    Consecutive numbers, as a vendor with a fixed monthly fee sends them, do not count.
    """
    a, b = normalize_invoice_number(left), normalize_invoice_number(right)
    if not a or not b:
        return False
    short, long = sorted((a, b), key=len)
    if len(short) >= 4 and (
        long.startswith(short)
        and long[len(short) :].isalpha()
        or long.endswith(short)
        and long[: -len(short)].isalpha()
    ):
        return True
    if len(a) != len(b):
        return False
    different = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
    return (
        len(different) == 2
        and different[1] == different[0] + 1
        and a[different[0]] == b[different[1]]
        and a[different[1]] == b[different[0]]
    )


# --- Order -----------------------------------------------------------------


def check_order(ctx: Context) -> None:
    inv = ctx.invoice
    if inv.doc_type == "credit_note":
        return
    fits = ctx.suggested_order.po_number if ctx.suggested_order else None
    hint = f" {fits} fits every line." if fits else ""
    for number in ctx.unknown_orders:
        ctx.add("order.not_found", f"Purchase order {number} does not exist.{hint}", expected=fits, actual=number)
    if not ctx.unknown_orders and (not ctx.orders or ctx.suggested_order):
        exempt = ctx.param("order.missing", "exempt_categories", [])
        if not (ctx.vendor and ctx.vendor.category in exempt):
            ctx.add("order.missing", f"The invoice names no purchase order.{hint}", expected=fits)
    for order in ctx.orders:
        if ctx.vendor and order.vendor_id not in (ctx.vendor.vendor_id, *ctx.same_vendor):
            ctx.add(
                "order.other_vendor",
                f"{order.po_number} was placed with vendor {order.vendor_id}, not {ctx.vendor.name}.",
                expected=order.vendor_id,
                actual=ctx.vendor.vendor_id,
            )
        if order.status != "open":
            ctx.add(
                "order.not_open",
                f"{order.po_number} is {order.status}.",
                expected="open",
                actual=order.status,
            )
        if order.order_date and inv.invoice_date and order.order_date > inv.invoice_date:
            ctx.add(
                "order.after_invoice",
                f"{order.po_number} was placed on {order.order_date}, after the invoice of {inv.invoice_date}.",
                expected=f"on or before {inv.invoice_date}",
                actual=str(order.order_date),
            )
        if inv.currency and inv.currency != order.currency:
            ctx.add(
                "order.currency",
                f"{order.po_number} is in {order.currency}, the invoice in {inv.currency}. Prices were not compared.",
                expected=order.currency,
                actual=inv.currency,
            )


def check_lines(ctx: Context) -> None:
    inv = ctx.invoice
    if inv.doc_type == "credit_note" or not ctx.orders:
        return
    tolerance, currencies = ctx.tolerances, {o.po_number: o.currency for o in ctx.orders}
    billed: dict[tuple[str, int], list[tuple[InvoiceLine, LineMatch]]] = defaultdict(list)
    overcharged: dict[tuple[str, int], Decimal] = defaultdict(lambda: ZERO)
    for line, match in ctx.pairs():
        if match.po_number is None:
            if is_extra(line.description):
                continue  # judged together with the other charges
            ctx.add(
                "line.not_on_order",
                f'Line {line.line_no}, "{_excerpt(line.description, 60)}", is not on the order.',
                line_no=line.line_no,
                impact=line.line_total,
            )
            continue
        if match.score < ctx.profile.matching.auto_score:
            ctx.add(
                "line.uncertain_match",
                f'Line {line.line_no}, "{_excerpt(line.description, 60)}", is similar to order line {match.po_line},'
                f' "{_excerpt(_ordered_as(ctx, match), 60)}", but may be another item.',
                line_no=line.line_no,
                impact=line.line_total,
            )
        if match.quantity_in_po_unit is None:
            ctx.add(
                "line.unit",
                f"Line {line.line_no} is in {line.unit}, the order in {match.po_unit}. No conversion is set up.",
                line_no=line.line_no,
                expected=match.po_unit,
                actual=line.unit,
                impact=line.line_total,
            )
            continue
        for part in [match, *match.also]:
            billed[(part.po_number, part.po_line)].append((line, part))
            if inv.currency == currencies[part.po_number]:
                _check_price(ctx, tolerance, line, part, overcharged)
    for items in billed.values():
        _check_quantity(ctx, tolerance, items)


def _check_price(
    ctx: Context,
    tolerance: Tolerances,
    line: InvoiceLine,
    match: LineMatch,
    overcharged: dict[tuple[str, int], Decimal],
) -> None:
    difference = match.price_in_po_unit - match.po_price
    if abs(difference) < Decimal("0.00005"):
        return
    impact = difference * match.quantity_in_po_unit
    percent = abs(difference / match.po_price * 100) if match.po_price else Decimal("100")
    taken_back = match.quantity_in_po_unit < 0  # then a lower price is the one that costs us money
    details = {
        "line_no": line.line_no,
        "expected": fmt(match.po_price),
        "actual": fmt(match.price_in_po_unit),
        "impact": impact,
    }
    if impact <= 0:
        if percent > tolerance.price_pct:
            ctx.add(
                "line.price_below",
                f"Line {line.line_no}: price is {percent:.1f}% {'above the order, for goods taken back' if taken_back else 'below the order'}.",
                **details,
            )
        return
    # Summed per order line, so that splitting a line does not get around the limit.
    key = (match.po_number, match.po_line)
    earlier = overcharged_earlier(ctx, match)
    if key not in overcharged:
        overcharged[key] = earlier
    overcharged[key] += impact
    reasons = []
    if percent > tolerance.price_pct:
        reasons.append(f"{fmt_qty(tolerance.price_pct)}%")
    if tolerance.price_abs is not None and overcharged[key] > tolerance.price_abs:
        reasons.append(f"{fmt(tolerance.price_abs)} per order line")
    if reasons:
        ctx.add(
            "line.price",
            f"Line {line.line_no}: {fmt(match.price_in_po_unit)} instead of {fmt(match.po_price)},"
            f" {percent:.1f}% {'below the order for goods taken back,' if taken_back else 'above the order'}"
            f" and {fmt(impact)} in total{f', after {fmt(earlier)} on earlier invoices' if earlier else ''}."
            f" The limit is {' and '.join(reasons)}.",
            **details,
        )


def overcharged_earlier(ctx: Context, match: LineMatch) -> Decimal:
    """What earlier invoices cost more than agreed on this order line. Otherwise many small invoices, each just inside
    the limit, would get around it. Needs the amounts per line in the data of the ERP."""
    key, total = po_line_key(match.po_number, match.po_line), ZERO
    for past in ctx.history:
        if key in past.amounts and same_number(past, ctx.invoice) != "yes" and past.currency in (None, ctx.invoice.currency):
            total += past.amounts[key] - past.quantities.get(key, ZERO) * match.po_price
    return max(total, ZERO)


def _ordered_as(ctx: Context, match: LineMatch) -> str:
    order = next(o for o in ctx.orders if o.po_number == match.po_number)
    return next(x.description for x in order.lines if x.line_no == match.po_line)


def _check_quantity(ctx: Context, tolerance: Tolerances, items: list[tuple[InvoiceLine, LineMatch]]) -> None:
    line, match = items[0]
    now = sum((m.quantity_in_po_unit for _, m in items), ZERO)
    before = match.previously_invoiced or ZERO
    slack = 1 + tolerance.quantity_pct / 100
    unit, earlier = (
        f" {match.po_unit}" if match.po_unit else "",
        f" ({fmt_qty(before)} invoiced earlier)" if before else "",
    )
    where = f"Order {match.po_number}, line {match.po_line}"
    if now + before > match.ordered * slack:
        excess = now + before - match.ordered
        ctx.add(
            "line.over_ordered",
            f"{where}: {fmt_qty(now)}{unit} invoiced{earlier}, but only {fmt_qty(match.ordered)} ordered.",
            line_no=line.line_no,
            expected=fmt_qty(match.ordered - before),
            actual=fmt_qty(now),
            impact=excess * match.po_price,
        )
    elif match.received is not None and now + before > match.received * (1 + tolerance.received_pct / 100):
        excess = now + before - match.received
        ctx.add(
            "line.not_received",
            f"{where}: {fmt_qty(now)}{unit} invoiced{earlier}, but "
            + (f"only {fmt_qty(match.received)} received." if match.received else "no goods receipt is booked."),
            line_no=line.line_no,
            expected=fmt_qty(match.received - before),
            actual=fmt_qty(now),
            impact=excess * match.po_price,
        )


_EXTRA = re.compile(
    r"\b(freight|carriage|shipping|postage|\w*surcharge|fuel levy|toll)\b"
    r"|\b(delivery|packing|packaging|handling|courier|insurance)\s+(charge|fee|cost)s?\b|^\s*(packing|packaging)\s*$",
    re.I,
)


def is_extra(description: str) -> bool:
    """Freight and the like. Some vendors print it as a line of the item table instead of below it."""
    return bool(_EXTRA.search(description))


def _on_order(ctx: Context, charge: Charge, spent: dict[tuple[str, int], Decimal]) -> bool:
    """The order has a line of its own for this charge, and enough of it is left. `spent`: by earlier charges."""
    matched = {(m.po_number, m.po_line) for m in ctx.matches}
    for order in ctx.orders:
        for line in order.lines:
            key = (order.po_number, line.line_no)
            alike = (
                ctx.charge_lines.get(charge.description) == key
                or fuzz.token_set_ratio(charge.description.casefold(), line.description.casefold()) >= 85
            )
            if alike and key not in matched and order.currency == ctx.invoice.currency:
                left = line.quantity - previously_invoiced(ctx.history, ctx.invoice, *key)
                if spent[key] + charge.amount > left * line.unit_price:
                    return False
                spent[key] += charge.amount
                return True
    return False


def unplanned_charges(ctx: Context) -> list[Charge]:
    """Charges that are not on the order, if together they pass the limit."""
    if ctx.invoice.doc_type != "invoice":
        return []
    lines = [
        Charge(description=line.description, amount=line.line_total)
        for line, match in ctx.pairs()
        if match.po_number is None and is_extra(line.description) and ctx.orders
    ]
    spent: dict[tuple[str, int], Decimal] = defaultdict(lambda: ZERO)
    extra = [c for c in [*ctx.invoice.charges, *lines] if c.amount > 0 and not _on_order(ctx, c, spent)]
    return extra if sum((c.amount for c in extra), ZERO) > ctx.tolerances.charges_abs else []


def check_charges(ctx: Context) -> None:
    if extra := unplanned_charges(ctx):
        total, limit = sum((c.amount for c in extra), ZERO), ctx.tolerances.charges_abs
        names = ", ".join(f"{c.description} {fmt(c.amount)}" for c in extra)
        ctx.add(
            "charge.unplanned",
            f"Not on the order: {names}. "
            + (f"Extra charges are accepted up to {fmt(limit)}." if limit else "No extra charges are accepted."),
            expected=fmt(limit),
            actual=fmt(total),
            impact=total,
        )


def check_terms(ctx: Context) -> None:
    inv, agreed = ctx.invoice, ctx.vendor and ctx.vendor.payment_terms_days
    stated = [inv.payment_terms_days] if inv.payment_terms_days is not None else []
    if inv.due_date and inv.invoice_date:
        stated.append((inv.due_date - inv.invoice_date).days)
    days = min(stated, default=None)  # if the document contradicts itself, the earlier date counts
    if agreed and days is not None and days < agreed:
        ctx.add(
            "terms.shorter",
            f"The invoice asks for payment in {days} days. {agreed} days are agreed.",
            expected=str(agreed),
            actual=str(days),
        )


def check_credit_note(ctx: Context) -> None:
    inv = ctx.invoice
    if inv.doc_type != "credit_note":
        return
    wanted = normalize_invoice_number(inv.referenced_invoice)
    original = next(
        (p for p in ctx.history if wanted and p.doc_type == "invoice" and normalize_invoice_number(p.invoice_number) == wanted),
        None,
    )
    credited = sum(
        (
            p.gross_total or ZERO
            for p in ctx.history
            if p.doc_type == "credit_note"
            and normalize_invoice_number(p.credits_invoice) == wanted
            and same_number(p, inv) != "yes"
        ),
        ZERO,
    )
    if original is None:
        named = (
            f"Invoice {inv.referenced_invoice} is not on record."
            if wanted
            else "No original invoice is named."
        )
        ctx.add("credit.reference", named)
    elif (
        original.gross_total is not None
        and inv.gross_total is not None
        and abs(inv.gross_total) + credited > original.gross_total + ctx.tolerances.rounding_abs
    ):
        ctx.add(
            "credit.exceeds_invoice",
            f"The credit is larger than invoice {original.invoice_number}."
            if not credited
            else f"Together with earlier credits of {fmt(credited)}, this is more than invoice {original.invoice_number}.",
            expected=fmt(original.gross_total - credited),
            actual=fmt(abs(inv.gross_total)),
        )


# --- Custom rules from company.yaml ----------------------------------------


def _facts(ctx: Context) -> dict[str, Any]:
    amount = base_amount(ctx.profile, ctx.invoice)
    return {
        "invoice": ctx.invoice,
        "vendor": ctx.vendor,
        "order": ctx.orders[0] if ctx.orders else None,
        "lines": ctx.invoice.lines,
        "charges": ctx.invoice.charges,
        "amount_base": amount,
    }


def validate_condition_field(path: str) -> None:
    roots = {
        "invoice": Invoice,
        "vendor": Vendor,
        "order": PurchaseOrder,
        "lines": InvoiceLine,
        "charges": Charge,
    }
    root, _, attribute = path.partition(".")
    if path != "amount_base" and (root not in roots or attribute not in roots[root].model_fields):
        raise ConfigError(f"custom rule: unknown field '{path}'")


def _holds(condition: Condition, facts: dict[str, Any]) -> bool:
    root, _, attribute = condition.field.partition(".")
    value = facts[root]
    if attribute:
        value = (
            [getattr(x, attribute) for x in value]
            if isinstance(value, list)
            else getattr(value, attribute, None)
        )
    if condition.op == "is_empty":
        return value in (None, "", []) or isinstance(value, list) and all(x in (None, "") for x in value)
    if condition.op == "not_empty":
        return not _holds(Condition(field=condition.field, op="is_empty"), facts)
    values = value if isinstance(value, list) else [value]  # for lines: true if any line matches
    return any(_compare(x, condition.op, condition.value) for x in values if x is not None)


_OPERATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}


def _compare(actual: Any, op: str, wanted: Any) -> bool:
    def like(value: Any) -> Any:
        if isinstance(actual, Decimal):
            return Decimal(str(value))
        if isinstance(actual, date) and isinstance(value, str):
            return date.fromisoformat(value)
        return value.casefold() if isinstance(value, str) else value

    left = like(actual) if isinstance(actual, str) else actual
    if op in ("in", "not_in"):
        return (left in [like(x) for x in wanted]) == (op == "in")
    if op == "contains":
        options = wanted if isinstance(wanted, list) else [wanted]
        return any(str(x).casefold() in str(actual).casefold() for x in options)
    return _OPERATORS[op](left, like(wanted))


def rules_that_hold(ctx: Context) -> list[CustomRule]:
    facts = _facts(ctx)
    return [r for r in ctx.profile.custom_rules if all(_holds(condition, facts) for condition in r.when)]


def check_custom_rules(ctx: Context) -> None:
    for rule in rules_that_hold(ctx):
        code, severity, message = f"custom.{rule.id}", rule.severity, rule.message
        if reason := ctx.cleared_rules.get(rule.id):  # stays visible, but does not stop the invoice
            severity, message = Severity.INFO, f"{rule.message} The model says that this does not apply here: {reason}"
        ctx.catalogue[code] = Spec(severity, rule.owner, rule.message, rule.message)
        ctx.add(code, message)


def base_amount(profile: CompanyProfile, invoice: Invoice) -> Decimal | None:
    """Invoice amount in the company's own currency. None if there is no exchange rate."""
    if invoice.gross_total is None or invoice.currency is None:
        return None
    if invoice.currency == profile.company.base_currency:
        return abs(invoice.gross_total)
    rate = profile.company.fx_rates.get(invoice.currency)
    return None if rate is None else abs(invoice.gross_total) * rate


def check_exchange_rate(ctx: Context) -> None:
    inv = ctx.invoice
    if inv.gross_total is not None and inv.currency and base_amount(ctx.profile, inv) is None:
        ctx.add(
            "currency.no_rate", f"No {inv.currency} rate is set, so the approval level cannot be determined."
        )


CHECKS: list[Check] = [
    check_document,
    check_extraction,
    check_corrections,
    check_arithmetic,
    check_tax,
    check_tax_country,
    check_vendor,
    check_duplicates,
    check_order,
    check_lines,
    check_charges,
    check_terms,
    check_credit_note,
    check_exchange_rate,
    check_custom_rules,
]


def settle(history: list[PostedInvoice], orders: list[PurchaseOrder]) -> list[PostedInvoice]:
    """What earlier documents really mean for these orders.

    - An invoice that was approved here and then posted is in both places, but was invoiced once.
    - A credit at the full price is for returned goods, which may be delivered again. One for a part of the price is a
      correction: the goods stay, and so does the invoiced quantity. Without an amount, nobody can tell, so it stays too.
    """
    prices = {po_line_key(o.po_number, x.line_no): x.unit_price for o in orders for x in o.lines}
    erp, queue = ([p for p in history if p.origin == origin] for origin in ("erp", "queue"))

    def same(a: PostedInvoice, b: PostedInvoice) -> bool:
        return a.vendor_id == b.vendor_id and a.doc_type == b.doc_type and same_number(a, b) == "yes"

    settled = []
    for past in [*erp, *(q for q in queue if not any(same(q, p) for p in erp))]:
        here = next((q for q in queue if past.origin == "erp" and q.quantities and same(q, past)), None)
        source = here if here and not past.quantities else past
        kept = {}
        for key, quantity in source.quantities.items():
            full = abs(source.amounts.get(key, ZERO)) >= abs(quantity) * prices.get(key, ZERO) * Decimal("0.98")
            if quantity >= 0 or full:
                kept[key] = quantity
        amounts = past.amounts or (here.amounts if here else {})
        settled.append(past.model_copy(update={"quantities": kept, "amounts": amounts}))
    return settled


def previously_invoiced(
    history: list[PostedInvoice], invoice: Invoice, po_number: str, line_no: int
) -> Decimal:
    """Quantity billed earlier, less what was credited. The same invoice number is left out: that is a duplicate,
    not a delivery."""
    total = sum(
        (
            past.quantities.get(po_line_key(po_number, line_no), ZERO)
            for past in history
            if same_number(past, invoice) != "yes"
        ),
        ZERO,
    )
    return max(total, ZERO)  # a credit for an invoice that is too old for the export makes no extra room
