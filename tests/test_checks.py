"""The gold cases, plus random correct and random wrong invoices."""

from __future__ import annotations

import random
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

import pytest
from render import LAYOUTS

from apmatch.connectors.tables import po_line_key
from apmatch.evaluation import evaluate
from apmatch.models import Charge, Invoice, InvoiceLine, Outcome, Severity
from conftest import COMPANIES, EVALS, TODAY

NAMES = ("nordwerk", "brightdesk", "harborline")


@pytest.mark.parametrize("company", NAMES)
def test_gold_cases(company):
    report = evaluate(EVALS / company, COMPANIES)
    wrong = [
        c
        for c in report["cases"]
        if c["expected"] != c["actual"] or c["missed"] or c["extra"] or not c["info_ok"]
    ]
    assert not wrong
    assert report["summary"]["field_accuracy"] == 1


def total(inv: Invoice) -> Invoice:
    for line in inv.lines:
        line.line_total = (line.quantity * line.unit_price).quantize(Decimal("0.01"))
    inv.net_total = sum(x.line_total for x in inv.lines) + sum(c.amount for c in inv.charges)
    inv.tax_total = (inv.net_total * inv.lines[0].tax_rate / 100).quantize(Decimal("0.01"))
    inv.gross_total = inv.net_total + inv.tax_total
    return inv


def random_invoice(p, rng: random.Random) -> Invoice:
    """A correct invoice for a random open order that nothing was billed on yet."""
    options = []
    for vendor in (v for v in p.connector.vendors() if v.status == "active" and v.category != "software"):
        billed = {key for past in p.connector.posted_invoices(vendor.vendor_id) for key in past.quantities}
        for order in p.connector.open_orders(vendor.vendor_id):
            got = defaultdict(Decimal)
            for r in p.connector.receipts(order.po_number):
                got[r.po_line] += r.quantity
            usable = order.currency == p.profile.company.base_currency and all(
                (p.profile.matching.mode == "two_way" or got[x.line_no] >= x.quantity)
                and po_line_key(order.po_number, x.line_no) not in billed
                and "Laptop" not in x.description
                for x in order.lines
            )
            if usable:
                options.append((vendor, order))
    vendor, order = rng.choice(options)
    issued = TODAY - timedelta(days=rng.randint(1, 11))
    lines = [
        InvoiceLine(line_no=n, description=x.description, sku=rng.choice([x.sku, x.vendor_sku, None]), unit=x.unit,
                    quantity=max(Decimal(1), (x.quantity * rng.randint(2, 10) / 10).quantize(Decimal(1))),
                    unit_price=x.unit_price, line_total=Decimal(0), tax_rate=p.profile.tax.allowed_rates[0] if vendor.tax_id[:2] == p.profile.company.country else 0)
        for n, x in enumerate(rng.sample(order.lines, len(order.lines)), start=1)
    ]  # fmt: skip
    return total(Invoice(
        invoice_number=f"R-{rng.randint(10**6, 10**7)}", invoice_date=issued, vendor_name=vendor.name,
        due_date=issued + timedelta(days=vendor.payment_terms_days or 30), vendor_tax_id=vendor.tax_id,
        vendor_iban=vendor.ibans[0], buyer_name=p.profile.company.legal_names[0], po_numbers=[order.po_number],
        currency=order.currency, lines=lines,
    ))  # fmt: skip


def price(inv, rng):
    inv.lines[-1].unit_price = (
        inv.lines[-1].unit_price * Decimal(rng.randint(106, 300)) / 100 + Decimal("0.01")
    ).quantize(Decimal("0.01"))
    return total(inv)


def quantity(inv, rng):
    inv.lines[0].quantity *= rng.randint(12, 90)
    return total(inv)


def extra_line(inv, rng):
    amount = Decimal(rng.randint(5, 900))
    inv.lines.append(
        InvoiceLine(
            line_no=99,
            description="Administrative handling package",
            quantity=1,
            unit="ea",
            unit_price=amount,
            line_total=amount,
            tax_rate=inv.lines[0].tax_rate,
        )
    )
    return total(inv)


def same_line_twice(inv, rng):
    inv.lines += [x.model_copy() for x in inv.lines for _ in range(9)]  # more than any order has, even for a small part of it
    return total(inv)


def charge(inv, rng):
    inv.charges = [Charge(description="Fuel surcharge", amount=Decimal(rng.randint(151, 999)))]
    return total(inv)


def bank(inv, rng):
    inv.vendor_iban = "LT121000011101001000"
    return inv


def gross(inv, rng):
    inv.gross_total += Decimal(rng.randint(1, 500))
    return inv


def hidden_total(inv, rng):
    inv.lines[0].line_total += Decimal(rng.randint(1, 500))
    return inv


def tax(inv, rng):
    inv.tax_total += Decimal(rng.randint(1, 50))
    inv.gross_total = inv.net_total + inv.tax_total
    return inv


def buyer(inv, rng):
    inv.buyer_name = "Orchard Hill Trading"
    return inv


def currency(inv, rng):
    inv.currency = "CHF"
    return inv


def order(inv, rng):
    inv.po_numbers = ["PO-DOES-NOT-EXIST"]
    return inv


MISTAKES = [
    price,
    quantity,
    extra_line,
    same_line_twice,
    charge,
    bank,
    gross,
    hidden_total,
    tax,
    buyer,
    currency,
    order,
]


@pytest.mark.parametrize("company", NAMES)
def test_random_correct_invoices_pass(pipeline, company):
    p, rng = pipeline(company), random.Random(company)
    for _ in range(40):
        inv = random_invoice(p, rng)
        layout = rng.choice(list(LAYOUTS))
        result = p.process(LAYOUTS[layout](inv, []), "x")
        problems = [f.message for f in result.findings if f.severity is not Severity.INFO]
        assert result.decision.outcome is Outcome.APPROVE, (layout, inv.po_numbers, problems)


@pytest.mark.parametrize("mistake", MISTAKES, ids=lambda f: f.__name__)
@pytest.mark.parametrize("company", NAMES)
def test_random_wrong_invoices_never_pass(pipeline, company, mistake):
    p, rng = pipeline(company), random.Random(f"{company}{mistake.__name__}")
    for _ in range(12):
        inv = mistake(random_invoice(p, rng), rng)
        layout = rng.choice(list(LAYOUTS))
        result = p.process(LAYOUTS[layout](inv, []), "x")
        assert result.decision.outcome is not Outcome.APPROVE, (layout, inv.model_dump(mode="json"))


@pytest.mark.parametrize("data", [b"", b"hello", b"%PDF-1.4 broken", b"<Invoice", b"<html></html>",
                                  b'<!DOCTYPE a [<!ENTITY x "y">]><Invoice>&x;</Invoice>', b"<Invoice/>"])  # fmt: skip
def test_unreadable_files_go_to_a_person(pipeline, data):
    result = pipeline("nordwerk").process(data, "strange.bin")
    assert result.decision.outcome is Outcome.REVIEW


def test_splitting_a_line_does_not_avoid_the_price_limit(pipeline):
    """Nordwerk allows EUR 50 per order line. Four lines of EUR 40 extra are still EUR 160 too much."""
    p = pipeline("nordwerk")
    order = next(
        o for o in p.connector.open_orders("V-10010") if [x.quantity for x in o.lines] == [Decimal(200)]
    )
    item = order.lines[0]
    rng = random.Random(1)
    inv = random_invoice(p, rng)
    inv.po_numbers = [order.po_number]
    inv.lines = [
        InvoiceLine(line_no=n, description=item.description, sku=item.sku, quantity=40, unit="ea",
                    unit_price=item.unit_price + 1, line_total=0, tax_rate=19)
        for n in range(1, 5)
    ]  # fmt: skip
    vendor = next(v for v in p.connector.vendors() if v.vendor_id == "V-10010")
    inv.vendor_name, inv.vendor_tax_id, inv.vendor_iban = vendor.name, vendor.tax_id, vendor.ibans[0]
    result = p.process(LAYOUTS["ubl"](total(inv), []), "x.xml")
    assert "line.price" in [f.code for f in result.findings]


@pytest.mark.parametrize("company", NAMES)
def test_missing_order_number_names_the_likely_order(pipeline, case, company):
    result = pipeline(company).process(*case(company, "order_number_missing"))
    assert "fits every line" in result.findings[0].message
