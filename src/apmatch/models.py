"""Domain model. Every company's data is translated into these types before any logic runs."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Any, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict, Field

ZERO = Decimal("0")


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Documents -------------------------------------------------------------


class InvoiceLine(Model):
    line_no: int
    description: str
    sku: str | None = None
    quantity: Decimal
    unit: str | None = None
    unit_price: Decimal
    line_total: Decimal
    tax_rate: Decimal | None = None
    po_number: str | None = None
    po_line: int | None = None


class Charge(Model):
    """A document-level amount that is not an ordered item, e.g. freight. Discounts are negative."""

    description: str
    amount: Decimal


class CashDiscount(Model):
    """Percent of the gross total that may be deducted when paying within so many days after the invoice date."""

    percent: Decimal = Field(gt=0, lt=100)
    days: int = Field(ge=0, le=365)


class Invoice(Model):
    doc_type: Literal["invoice", "credit_note"] = "invoice"
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    payment_terms_days: int | None = None
    cash_discount: CashDiscount | None = None
    vendor_name: str | None = None
    vendor_tax_id: str | None = None
    vendor_iban: str | None = None
    buyer_name: str | None = None
    po_numbers: list[str] = Field(default_factory=list)
    referenced_invoice: str | None = None
    currency: str | None = None
    lines: list[InvoiceLine] = Field(default_factory=list)
    charges: list[Charge] = Field(default_factory=list)
    net_total: Decimal | None = None
    tax_total: Decimal | None = None
    gross_total: Decimal | None = None


class Correction(Model):
    """A value that a person changed. `before` is what was read."""

    field: str
    label: str
    before: str | None = None
    after: str | None = None
    by: str


class ExtractedDocument(Model):
    """An invoice plus how it was read, so later steps can judge how far to trust it."""

    invoice: Invoice
    method: Literal["ubl", "cii", "hybrid", "llm", "layout", "manual"]
    raw_text: str = ""
    page_text: str | None = None  # hybrid only: what the PDF page says, without the data inside the PDF
    warnings: list[str] = Field(default_factory=list)  # each one sends the invoice to a person
    remarks: list[str] = Field(default_factory=list)  # for information only
    pressure: list[str] = Field(default_factory=list)  # quotes that try to talk the reader out of checking
    corrections: list[Correction] = Field(default_factory=list)  # what differs from `as_read`
    as_read: Invoice | None = None  # only if a person changed something
    stopped_before: list[str] = Field(default_factory=list)  # why a corrected invoice was "Do not pay" before


# --- Master data -----------------------------------------------------------


class Vendor(Model):
    vendor_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    tax_id: str | None = None
    ibans: list[str] = Field(default_factory=list)
    status: Literal["active", "blocked"] = "active"
    category: str | None = None
    payment_terms_days: int | None = None
    email: str | None = None


class POLine(Model):
    line_no: int
    description: str
    sku: str | None = None
    vendor_sku: str | None = None
    quantity: Decimal
    unit: str | None = None
    unit_price: Decimal
    receipt_required: bool | None = None  # None: use the company default


class PurchaseOrder(Model):
    po_number: str
    vendor_id: str
    currency: str
    status: Literal["open", "closed", "cancelled"] = "open"
    order_date: date | None = None
    requester: str | None = None
    cost_center: str | None = None
    lines: list[POLine] = Field(default_factory=list)


class Receipt(Model):
    receipt_no: str
    po_number: str
    po_line: int
    quantity: Decimal
    received_on: date | None = None


class PostedInvoice(Model):
    """An invoice already in the books. Quantities and amounts per PO line drive the checks of partial invoices.

    For a credit note, the total is positive as printed, but quantities and amounts are negative, so that sums are right."""

    vendor_id: str
    doc_type: Literal["invoice", "credit_note"] = "invoice"
    invoice_number: str
    credits_invoice: str | None = None
    invoice_date: date | None = None
    gross_total: Decimal | None = None
    currency: str | None = None
    quantities: dict[str, Decimal] = Field(default_factory=dict)  # "PO|line" -> quantity in PO unit
    amounts: dict[str, Decimal] = Field(default_factory=dict)  # "PO|line" -> net amount
    account: str | None = None  # where it was booked
    cost_center: str | None = None
    origin: Literal["erp", "queue"] = "erp"


# --- Results ---------------------------------------------------------------


def days_after(day: date, days: int) -> date | None:
    """None if the invoice names an impossible year."""
    try:
        return day + timedelta(days=days)
    except OverflowError:
        return None


class Severity(StrEnum):
    INFO = "info"
    REVIEW = "review"
    BLOCK = "block"


class Outcome(StrEnum):
    APPROVE = "approve"
    REVIEW = "review"
    REJECT = "reject"  # do not pay as it is. A person still decides whether to hold, return or reject the invoice

    @property
    def label(self) -> str:
        return {"approve": "Ready to approve", "review": "Check first", "reject": "Do not pay"}[self.value]

    @property
    def rank(self) -> int:
        """The most urgent comes first."""
        return ["reject", "review", "approve"].index(self.value)


class Citation(Model):
    document: str
    section: str
    text: str


class Finding(Model):
    code: str
    title: str
    severity: Severity
    message: str
    owner: str  # team that can resolve it
    line_no: int | None = None
    expected: str | None = None
    actual: str | None = None
    impact: Decimal | None = None  # money at stake, in invoice currency
    citation: Citation | None = None


class SecondCheck(Model):
    """What the model says about an invoice that the rules would approve."""

    answer: Literal["pay", "stop"]
    reason: str
    policy: str | None = None
    team: str = "accounts_payable"
    only_sums: bool = False  # the objection is about arithmetic and nothing else


class LineMatch(Model):
    invoice_line: int
    po_number: str | None = None
    po_line: int | None = None
    score: float = 0
    method: str = "none"
    quantity_in_po_unit: Decimal | None = None
    price_in_po_unit: Decimal | None = None
    ordered: Decimal | None = None
    received: Decimal | None = None
    previously_invoiced: Decimal | None = None
    po_unit: str | None = None
    po_price: Decimal | None = None
    also: list[LineMatch] = Field(default_factory=list)  # the rest, if one line covers several orders


class Investigation(Model):
    """Explanation for the reviewer. Written by the LLM agent, or by a template without one."""

    author: Literal["llm", "template"]
    summary: str
    likely_cause: str = ""
    next_steps: list[str] = Field(default_factory=list)
    vendor_message: str | None = None
    escalate: bool = False
    escalation_reason: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    usage: dict[str, int] = Field(default_factory=dict)
    error: str | None = None


class Decision(Model):
    outcome: Outcome
    reasons: list[str]
    approver_role: str
    assigned_to: str
    amount_base_currency: Decimal | None = None


class Coding(Model):
    """Where earlier invoices of this vendor were booked. For invoices without an order, which say nothing about it."""

    account: str
    cost_center: str | None = None
    used: int  # by so many of the
    of: int  # last invoices


class Saving(NamedTuple):
    percent: Decimal
    until: date
    amount: Decimal


class Result(Model):
    company_id: str
    filename: str
    sha256: str
    document: ExtractedDocument | None
    vendor_id: str | None = None
    vendor_name: str | None = None
    same_vendor: list[str] = Field(default_factory=list)  # other vendor numbers with the same tax ID
    agreed_due_date: date | None = None  # invoice date plus the terms in the vendor record
    cost_centers: list[str] = Field(default_factory=list)  # from the orders
    coding: Coding | None = None
    matches: list[LineMatch] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    decision: Decision
    second_check: SecondCheck | None = None
    investigation: Investigation | None = None
    trace: list[str] = Field(default_factory=list)
    usage: dict[str, int] = Field(default_factory=dict)  # requests to the model, and their tokens

    @property
    def saving(self) -> Saving | None:
        """What early payment saves. The discount is taken from the total including VAT."""
        inv = self.document and self.document.invoice
        if not inv or not inv.cash_discount or inv.doc_type != "invoice" or not inv.invoice_date or not inv.gross_total:
            return None
        percent, days = inv.cash_discount.percent, inv.cash_discount.days
        amount = (inv.gross_total * percent / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        until = days_after(inv.invoice_date, days)
        return Saving(percent, until, amount) if until else None

    @property
    def payment_due(self) -> date | None:
        """The agreed terms count, unless the invoice gives more time."""
        printed = self.document.invoice.due_date if self.document else None
        return max((d for d in (printed, self.agreed_due_date) if d), default=None)
