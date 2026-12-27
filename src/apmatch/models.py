"""Domain model. Every company's data is translated into these types before any logic runs."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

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


class Invoice(Model):
    doc_type: Literal["invoice", "credit_note"] = "invoice"
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    payment_terms_days: int | None = None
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


class ExtractedDocument(Model):
    """An invoice plus how it was read, so later steps can judge how far to trust it."""

    invoice: Invoice
    method: Literal["ubl", "llm", "layout"]
    raw_text: str = ""
    warnings: list[str] = Field(default_factory=list)  # each one sends the invoice to a person
    remarks: list[str] = Field(default_factory=list)  # for information only
    pressure: list[str] = Field(default_factory=list)  # quotes that try to talk the reader out of checking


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
    """An invoice already in the books. Quantities per PO line drive partial-billing checks."""

    vendor_id: str
    invoice_number: str
    invoice_date: date | None = None
    gross_total: Decimal | None = None
    currency: str | None = None
    quantities: dict[str, Decimal] = Field(default_factory=dict)  # "PO|line" -> quantity in PO unit
    origin: Literal["erp", "queue"] = "erp"


# --- Results ---------------------------------------------------------------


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
        return {"approve": "Approve", "review": "Review", "reject": "Stop"}[self.value]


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


class Result(Model):
    company_id: str
    filename: str
    sha256: str
    document: ExtractedDocument | None
    vendor_id: str | None = None
    vendor_name: str | None = None
    agreed_due_date: date | None = None  # invoice date plus the terms in the vendor record
    cost_centers: list[str] = Field(default_factory=list)  # from the orders
    matches: list[LineMatch] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    decision: Decision
    second_check: SecondCheck | None = None
    investigation: Investigation | None = None
    trace: list[str] = Field(default_factory=list)

    @property
    def payment_due(self) -> date | None:
        """The agreed terms count, unless the invoice gives more time."""
        printed = self.document.invoice.due_date if self.document else None
        return max((d for d in (printed, self.agreed_due_date) if d), default=None)
