"""The model says what words mean, the code compares the numbers. A fake server plays the model."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal

import pytest

from apmatch.config import CustomRule, load_profile
from apmatch.models import (
    Charge,
    ExtractedDocument,
    Invoice,
    InvoiceLine,
    Outcome,
    POLine,
    PurchaseOrder,
    Severity,
)
from apmatch.pipeline import Pipeline
from conftest import COMPANIES, TODAY
from test_llm import FakeServer, say, verdict

ORDER = [("Senior consultant", "2", "800", None), ("Analyst", "3", "560", None), ("Bringing in and set-up", "1", "40", None)]


def answers(lines=(), charges=(), rules=()):
    return say({
        "lines": [{"number": a, "order_line": b} for a, b in lines],
        "charges": [{"number": a, "order_line": b} for a, b in charges],
        "rules": [{"number": a, "applies": b, "reason": "It is a service."} for a, b in rules],
    })  # fmt: skip


@pytest.fixture
def run(monkeypatch):
    """Brightdesk ordered 2 days of a senior, 3 days of an analyst and a delivery."""

    def process(server, lines, charges=(), order=ORDER, category="consulting", unit="day", llm=True, **settings):
        profile = load_profile(COMPANIES / "brightdesk")
        for name, value in settings.items():
            setattr(profile.llm, name, value)
        p = Pipeline(profile, server.llm() if llm else None, TODAY)
        vendor = next(v for v in p.connector.vendors() if v.status == "active").model_copy(update={"category": category})
        po = PurchaseOrder(po_number="PX1", vendor_id=vendor.vendor_id, currency="GBP", lines=[
            POLine(line_no=n * 10, description=d, sku=s, quantity=q, unit="day" if d != ORDER[2][0] else "ea", unit_price=price)
            for n, (d, q, price, s) in enumerate(order, start=1)])  # fmt: skip
        monkeypatch.setattr(p.connector, "vendors", lambda: [vendor])
        monkeypatch.setattr(p.connector, "purchase_order", {"PX1": po}.get)
        monkeypatch.setattr(p.connector, "posted_invoices", lambda _: [])
        items = [InvoiceLine(line_no=n, description=d, sku=s, quantity=q, unit=unit, unit_price=price,
                             line_total=Decimal(q) * Decimal(price), tax_rate=20) for n, (d, q, price, s) in enumerate(lines, start=1)]  # fmt: skip
        extra = [Charge(description=d, amount=a) for d, a in charges]
        net = sum(x.line_total for x in items) + sum(x.amount for x in extra)
        invoice = Invoice(
            doc_type="invoice", invoice_number="N-1", invoice_date=TODAY - timedelta(days=5), vendor_name=vendor.name,
            vendor_tax_id=vendor.tax_id, vendor_iban=vendor.ibans[0], buyer_name="Brightdesk Ltd", currency="GBP",
            po_numbers=["PX1"], lines=items, charges=extra, net_total=net, tax_total=net / 5, gross_total=net * 6 / 5,
        )  # fmt: skip
        result = p.process(b"", "x.pdf", document=ExtractedDocument(invoice=invoice, method="layout", raw_text="text"))
        return result, {f.code for f in result.findings if f.severity is not Severity.INFO}

    return process


SHEET = [("02 Nov: ledger mapping (S. Hale, senior)", "1", "800", None), ("03 Nov: closing calendar (S. Hale, senior)", "1", "800", None)]


def test_time_sheet_entries_belong_to_the_ordered_role(run):
    server = FakeServer(answers([(1, 1), (2, 1)]), verdict())
    result, codes = run(server, SHEET, investigate="never")
    assert (result.decision.outcome, codes) == (Outcome.APPROVE, set())
    assert {(m.po_line, m.method) for m in result.matches} == {(10, "meaning (AI)")}
    asked = json.dumps(server.requests[0])
    assert "800" not in asked  # the model sees no price, so it cannot excuse a difference


def test_the_numbers_are_still_checked_by_code(run):
    dear = [(d, q, "801", s) for d, q, _, s in SHEET]
    assert run(FakeServer(answers([(1, 1), (2, 1)])), dear, investigate="never")[1] == {"line.price"}
    long = [*SHEET, ("04 Nov: handover (S. Hale, senior)", "1", "800", None)]
    assert run(FakeServer(answers([(1, 1), (2, 1), (3, 1)])), long, investigate="never")[1] == {"line.over_ordered"}


@pytest.mark.parametrize("answer", [answers([(1, None), (2, None)]), answers([(1, 99), (2, 0)]), answers(), 500, say("nope")],
                         ids=["none", "no such line", "silent", "500", "text"])  # fmt: skip
def test_without_a_usable_answer_a_person_decides(run, answer):
    result, codes = run(FakeServer(answer), SHEET, investigate="never")
    assert result.decision.outcome is Outcome.REVIEW and codes == {"line.not_on_order"}


def test_another_item_number_is_never_explained_away(run):
    order = [("Cable gland M25", "5", "2", "CG25"), ("Cable gland M40", "5", "2", None)]
    lines = [("Cable gland M32", "5", "2", "CG32")]
    server = FakeServer(answers([(1, 1)]))
    result, codes = run(server, lines, order=order, investigate="never")
    assert codes and result.matches[0].method != "meaning (AI)"


def test_nothing_is_asked_if_all_is_clear_or_it_is_switched_off(run):
    clear = [("Senior consultant", "2", "800", None)]
    server = FakeServer(verdict())
    assert run(server, clear)[1] == set() and len(server.requests) == 1  # only the second check
    server = FakeServer()
    assert run(server, SHEET, judge_meaning=False, investigate="never")[1] == {"line.not_on_order"}
    assert not server.requests
    assert run(server, SHEET, llm=False)[1] == {"line.not_on_order"}


def test_a_charge_with_another_name(run):
    line, charge = [("Senior consultant", "2", "800", None)], [("Haulage to the third floor", "40")]
    assert run(FakeServer(answers(charges=[(1, 3)]), verdict()), line, charge)[1] == set()
    twice = [*charge, ("Haulage, second trip", "40")]  # the order has 40 once
    assert run(FakeServer(answers(charges=[(1, 3), (2, 3)])), line, twice, investigate="never")[1] == {"charge.unplanned"}
    assert run(FakeServer(answers(charges=[(1, None)])), line, charge, investigate="never")[1] == {"charge.unplanned"}


def test_a_word_rule_can_be_confirmed_or_cleared(run):
    order = [("Laptop rollout: support for staff", "2", "800", None)]
    line = [("Laptop rollout: support for staff", "2", "800", None)]
    result, codes = run(FakeServer(answers(rules=[(1, False)]), verdict()), line, order=order)
    assert codes == set() and result.decision.outcome is Outcome.APPROVE
    note = next(f for f in result.findings if f.code == "custom.hardware_on_services")
    assert note.severity is Severity.INFO and "It is a service." in note.message  # a person can still see it
    for answer in (answers(rules=[(1, True)]), answers(), 500):
        assert run(FakeServer(answer), line, order=order, investigate="never")[1] == {"custom.hardware_on_services"}


def test_only_rules_that_allow_it_are_put_to_the_model():
    condition = [{"field": "amount_base", "op": ">", "value": 1}]
    assert CustomRule(id="a", message="m", when=condition).confirm is False
    with pytest.raises(ValueError, match="confirm"):
        CustomRule(id="a", message="m", when=condition, severity="block", confirm=True)
    rules = {r.id: r.confirm for r in load_profile(COMPANIES / "brightdesk").custom_rules}
    assert [name for name, confirm in rules.items() if confirm] == ["hardware_on_services"]
