"""One invoice, start to finish: read, identify, match, check, decide, explain."""

from __future__ import annotations

import hashlib
import importlib.util
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from . import checks, meaning
from .checks import CATALOGUE, CHECKS, Check, Context, Spec
from .config import CompanyProfile, ConfigError, load_profile
from .connectors import Connector, connect
from .connectors.tables import po_line_key
from .decision import decide
from .extraction import ExtractionError, extract
from .investigator import investigate
from .llm import LLM, LLMError
from .matching import Units, find_vendor, match_lines, same_business, suggest_order
from .models import (
    ZERO,
    Coding,
    Decision,
    ExtractedDocument,
    Finding,
    Invoice,
    LineMatch,
    Outcome,
    PostedInvoice,
    PurchaseOrder,
    Result,
    SecondCheck,
    Severity,
)
from .normalize import compact
from .policy import PolicyLibrary
from .second_check import second_check, section
from .terms import find_cash_discount

History = Callable[[str], list[PostedInvoice]]  # vendor_id -> invoices waiting in our own queue


class Pipeline:
    def __init__(self, profile: CompanyProfile, llm: LLM | None = None, today: date | None = None) -> None:
        self.profile = profile
        self.llm = llm
        self._today = today
        self.connector: Connector = connect(profile)
        self.policies = PolicyLibrary(profile.root / "policies")
        self.units = Units(profile.matching)
        self.catalogue: dict[str, Spec] = dict(CATALOGUE)
        self.checks: list[Check] = list(CHECKS)
        self._load_plugin()
        self._validate()

    @classmethod
    def for_company(cls, folder: Path, use_llm: bool = True, today: date | None = None) -> Pipeline:
        profile = load_profile(folder)
        return cls(profile, LLM.available(profile.llm) if use_llm else None, today)

    def add_check(self, code: str, spec: Spec, check: Check) -> None:
        """Called by a company's plugins.py to add its own check."""
        if code in self.catalogue:
            raise ConfigError(f"plugins.py: check '{code}' already exists")
        self.catalogue[code] = spec
        self.checks.append(check)

    def _load_plugin(self) -> None:
        path = self.profile.root / "plugins.py"
        if not path.is_file():
            return
        spec = importlib.util.spec_from_file_location(f"apmatch_plugin_{self.profile.company.id}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.register(self)

    def _validate(self) -> None:
        unknown = set(self.profile.checks) - set(self.catalogue)
        if unknown:
            raise ConfigError(f"checks: unknown code(s) {sorted(unknown)}")
        for code, setting in self.profile.checks.items():
            if setting.policy and self.policies.get(setting.policy) is None:
                raise ConfigError(f"checks.{code}.policy: section '{setting.policy}' not found")
        for rule in self.profile.custom_rules:
            for condition in rule.when:
                checks.validate_condition_field(condition.field)

    # --- processing ---

    def process(
        self,
        data: bytes,
        filename: str,
        queued: History | None = None,
        document: ExtractedDocument | None = None,
    ) -> Result:
        """`document` is passed when a file that was read before is checked again."""
        if self.llm is None:
            return self._process(data, filename, queued, document)
        self.llm.take_usage()
        result = self._process(data, filename, queued, document)
        result.usage = self.llm.take_usage()
        return result

    def _process(self, data: bytes, filename: str, queued: History | None, document: ExtractedDocument | None) -> Result:
        digest = hashlib.sha256(data).hexdigest()
        company = self.profile.company.id
        try:
            document = document or extract(data, filename, self.profile, self.llm)
        except ExtractionError as exc:
            finding = Finding(
                code="extraction.failed",
                title="Document could not be read",
                severity=Severity.REVIEW,
                owner="accounts_payable",
                message=str(exc),
            )
            decision = decide(self.profile, None, [finding])
            return Result(
                company_id=company, filename=filename, sha256=digest, document=None, findings=[finding],
                decision=decision, trace=[f"Reading failed: {exc}"],
            )  # fmt: skip
        ctx, trace = self._context(document, queued)
        for check in self.checks:
            check(ctx)
        trace.append(f"{len(self.checks)} check groups run, {len(ctx.findings)} finding(s).")
        decision = decide(self.profile, ctx.invoice, ctx.findings)
        second = None
        if decision.outcome is Outcome.APPROVE and self.llm and self.profile.llm.second_check != "never":
            second = self._second_check(data, ctx, trace)
            decision = decide(self.profile, ctx.invoice, ctx.findings)
        report = investigate(ctx, decision, self.connector, self.llm)
        if report.escalate and decision.outcome is Outcome.APPROVE:
            decision = self._escalated(decision, report.escalation_reason)
            trace.append("The agent asked for a review although all checks passed.")
        trace.append(f"Recommendation: {decision.outcome.value}, assigned to {decision.assigned_to}.")
        return Result(
            company_id=company,
            filename=filename,
            sha256=digest,
            document=document,
            vendor_id=ctx.vendor and ctx.vendor.vendor_id,
            vendor_name=ctx.vendor.name if ctx.vendor else ctx.invoice.vendor_name,
            same_vendor=ctx.same_vendor,
            agreed_due_date=self._agreed_due_date(ctx),
            cost_centers=sorted({o.cost_center for o in ctx.orders if o.cost_center}),
            coding=self._coding(ctx),
            matches=ctx.matches,
            findings=ctx.findings,
            decision=decision,
            second_check=second,
            investigation=report,
            trace=trace,
        )

    @staticmethod
    def _agreed_due_date(ctx: Context) -> date | None:
        invoice, days = ctx.invoice, ctx.vendor and ctx.vendor.payment_terms_days
        if days is None or invoice.invoice_date is None or invoice.doc_type != "invoice":
            return None
        return invoice.invoice_date + timedelta(days=days)

    @staticmethod
    def _coding(ctx: Context) -> Coding | None:
        """An order says who pays. Without one, the best hint is where this vendor's earlier invoices were booked."""
        booked = [p for p in ctx.history if p.account and p.doc_type == "invoice"]
        recent = sorted(booked, key=lambda p: str(p.invoice_date), reverse=True)[:12]
        if ctx.orders or ctx.invoice.doc_type != "invoice" or not recent:
            return None
        (account, cost_center), used = Counter((p.account, p.cost_center) for p in recent).most_common(1)[0]
        return Coding(account=account, cost_center=cost_center, used=used, of=len(recent)) if used * 2 > len(recent) else None

    def _second_check(self, data: bytes, ctx: Context, trace: list[str]) -> SecondCheck | None:
        """Adds a finding if the model objects, or if it could not be asked: then nobody has looked at the meaning."""
        try:
            second = second_check(data, ctx, self.connector, self.llm, ctx.today)
        except LLMError as exc:
            ctx.add("second_check.unavailable", f"The rules found nothing, but the second check did not run: {exc}.")
            trace.append(f"Second check by the model failed: {exc}.")
            return None
        trace.append(f"Second check by the model: {second.answer}. {second.reason}")
        if second.answer == "stop" and second.only_sums and checks.sums_are_right(ctx):
            ctx.add(
                "second_check.wrong_sum",
                f"The AI second check doubted a sum, but every sum was recalculated and is right. It said: {second.reason}",
            )
        elif second.answer == "stop":
            ctx.add("second_check.objection", second.reason)
            if ctx.findings and ctx.findings[-1].code == "second_check.objection":
                ctx.findings[-1].owner = second.team
                ctx.findings[-1].citation = section(ctx, second.policy)
        return second

    @staticmethod
    def _escalated(decision: Decision, reason: str | None) -> Decision:
        return decision.model_copy(
            update={"outcome": Outcome.REVIEW, "reasons": [reason or "The agent asked for a review."]}
        )

    def _context(self, document: ExtractedDocument, queued: History | None) -> tuple[Context, list[str]]:
        invoice, matching = document.invoice, self.profile.matching
        invoice.cash_discount = invoice.cash_discount or find_cash_discount(document.raw_text)
        if (invoice.gross_total or ZERO) < 0:  # some vendors correct an invoice with a negative one
            invoice.doc_type = "credit_note"
        trace = [f"Read with method '{document.method}': {len(invoice.lines)} line(s)."]
        trace += [f"Remark by the reader: {remark}" for remark in document.remarks]
        vendor, basis = find_vendor(invoice, self.connector.vendors())
        trace.append(f"Vendor: {vendor.name} by {basis}." if vendor else "Vendor: not found.")

        orders: list[PurchaseOrder] = []
        unknown: list[str] = []
        numbers = [*invoice.po_numbers, *(line.po_number for line in invoice.lines if line.po_number)]
        for number in {compact(n): n for n in numbers}.values():
            order = self.connector.purchase_order(number)
            if order:
                orders.append(order)
            else:
                unknown.append(number)
        twins = [v.vendor_id for v in same_business(vendor, self.connector.vendors())] if vendor else []
        ids = [vendor.vendor_id, *twins] if vendor else []
        suggested = None
        if not orders and vendor and invoice.doc_type == "invoice":
            open_orders = [order for number in ids for order in self.connector.open_orders(number)]
            suggested = suggest_order(invoice, open_orders, matching, self.units)
            if suggested:
                orders = [suggested]
        trace.append(
            f"Orders: {', '.join(o.po_number for o in orders) or 'none'}{' (suggested)' if suggested else ''}."
        )

        history: list[PostedInvoice] = []
        for number in ids:
            history += self.connector.posted_invoices(number) + (queued(number) if queued else [])
        history = checks.settle(history, orders)
        if twins:
            trace.append(f"The same tax ID is also on file as {', '.join(twins)}. Their invoices and orders count too.")
        receipts = {o.po_number: self.connector.receipts(o.po_number) for o in orders}
        matches = match_lines(invoice, orders, matching, self.units)
        ctx = Context(
            profile=self.profile, document=document, today=self._today or date.today(), units=self.units,
            policies=self.policies, vendor=vendor, vendor_basis=basis, orders=orders, unknown_orders=unknown,
            suggested_order=suggested, receipts=receipts, history=history, matches=matches, same_vendor=twins,
            catalogue=dict(self.catalogue),
        )  # fmt: skip
        if self.llm and self.profile.llm.judge_meaning:
            try:
                meaning.ask(ctx, self.llm, self.units, trace.append)
            except LLMError as exc:  # the findings stay, so a person decides
                trace.append(f"The model could not be asked what words mean: {exc}.")
        self._add_quantities(ctx.matches, invoice, orders, receipts, history)
        matched = sum(1 for m in ctx.matches if m.po_number)
        trace.append(f"Matched {matched} of {len(ctx.matches)} line(s).")
        return ctx, trace

    def _add_quantities(
        self,
        matches: list[LineMatch],
        invoice: Invoice,
        orders: list[PurchaseOrder],
        receipts: dict,
        history: list,
    ) -> None:
        received: dict[tuple[str, int], Decimal] = defaultdict(lambda: ZERO)
        for number, items in receipts.items():
            for receipt in items:
                received[(number, receipt.po_line)] += receipt.quantity
        needs_receipt = {
            (o.po_number, line.line_no): (
                self.profile.matching.mode == "three_way"
                if line.receipt_required is None
                else line.receipt_required
            )
            for o in orders
            for line in o.lines
        }
        for match in matches:
            if match.po_number is None:
                continue
            key = (match.po_number, match.po_line)
            if needs_receipt[key]:
                match.received = received[key]
            match.previously_invoiced = checks.previously_invoiced(history, invoice, *key)
        self._share_out(matches, invoice, orders, received, needs_receipt, history)

    def _share_out(
        self,
        matches: list[LineMatch],
        invoice: Invoice,
        orders: list[PurchaseOrder],
        received: dict[tuple[str, int], Decimal],
        needs_receipt: dict[tuple[str, int], bool],
        history: list,
    ) -> None:
        """One invoice line may cover the same item on several orders that the invoice names. What does not fit
        on the first order goes to the others, as far as they have room. The rest stays and is reported."""

        def room(match: LineMatch) -> Decimal:
            limit = match.ordered if match.received is None else min(match.ordered, match.received)
            return max(limit - (match.previously_invoiced or ZERO), ZERO)

        used = {(m.po_number, m.po_line) for m in matches if m.po_number}
        for match in matches:
            alone = sum((m.po_number, m.po_line) == (match.po_number, match.po_line) for m in matches) == 1
            if match.po_number is None or match.quantity_in_po_unit is None or not alone:
                continue
            first = next(o for o in orders if o.po_number == match.po_number)
            item = next(x for x in first.lines if x.line_no == match.po_line)
            for order in orders:
                if order.po_number == first.po_number or order.currency != first.currency or order.status != "open":
                    continue
                for line in order.lines:
                    key, excess = (order.po_number, line.line_no), match.quantity_in_po_unit - room(match)
                    same = item.sku and compact(line.sku) == compact(item.sku) and line.unit == item.unit
                    if excess <= 0 or key in used or not same:
                        continue
                    part = match.model_copy(update={
                        "po_number": order.po_number, "po_line": line.line_no, "ordered": line.quantity,
                        "po_price": line.unit_price, "received": received[key] if needs_receipt[key] else None,
                        "previously_invoiced": checks.previously_invoiced(history, invoice, *key), "also": [],
                    })  # fmt: skip
                    part.quantity_in_po_unit = min(excess, room(part))
                    if part.quantity_in_po_unit > 0:
                        match.quantity_in_po_unit -= part.quantity_in_po_unit
                        match.also.append(part)
                        used.add(key)


def as_posted(result: Result) -> PostedInvoice | None:
    """A processed invoice in the shape of a booked one, so that later invoices are compared with it."""
    if result.document is None or result.vendor_id is None or not result.document.invoice.invoice_number:
        return None
    invoice, credit = result.document.invoice, result.document.invoice.doc_type == "credit_note"
    quantities: dict[str, Decimal] = defaultdict(lambda: ZERO)
    amounts: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for match in [part for m in result.matches for part in (m, *m.also)]:
        if not match.po_number or match.quantity_in_po_unit is None:
            continue
        key, quantity, price = po_line_key(match.po_number, match.po_line), match.quantity_in_po_unit, match.price_in_po_unit
        if credit:
            quantity, price = -abs(quantity), abs(price)
        amounts[key] += quantity * price
        quantities[key] += quantity
    return PostedInvoice(
        vendor_id=result.vendor_id, doc_type=invoice.doc_type, invoice_number=invoice.invoice_number,
        credits_invoice=invoice.referenced_invoice if credit else None, invoice_date=invoice.invoice_date,
        gross_total=abs(invoice.gross_total) if credit and invoice.gross_total else invoice.gross_total,
        currency=invoice.currency, quantities=dict(quantities), amounts=dict(amounts),
        origin="queue",
    )  # fmt: skip
