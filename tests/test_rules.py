"""One test for each rule that is easy to get wrong. The invoices are changed copies of correct ones."""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from apmatch.config import load_profile
from apmatch.connectors import connect
from apmatch.investigator import _tools
from apmatch.matching import same_legal_entity, score_line
from apmatch.models import (
    CashDiscount,
    Charge,
    ExtractedDocument,
    Invoice,
    InvoiceLine,
    POLine,
    PostedInvoice,
    Receipt,
)
from apmatch.normalize import fmt, fmt_qty, ibans_in
from apmatch.terms import find_cash_discount
from conftest import EVALS


@pytest.fixture
def check(pipeline, monkeypatch):
    """Judge an invoice that is given as data. Returns the outcome and the finding codes."""

    def run(company, invoice, text="text", pressure=(), history=(), receipts=None, config=None):
        p = pipeline(company)
        if config:
            config(p.profile)
        if history:
            monkeypatch.setattr(p.connector, "posted_invoices", lambda vendor_id: list(history))
        if receipts is not None:
            monkeypatch.setattr(p.connector, "receipts", lambda number: receipts)
        document = ExtractedDocument(invoice=invoice, method="layout", raw_text=text, pressure=list(pressure))
        result = p.process(b"", "x.pdf", document=document)
        return result.decision.outcome.value, {f.code for f in result.findings}

    return run


def gold(company: str, name: str) -> Invoice:
    cases = json.loads((EVALS / company / "gold.json").read_text(encoding="utf-8"))["cases"]
    return Invoice(**next(c["invoice"] for c in cases if c["file"].split("_", 1)[1].startswith(f"{name}.")))


def evals_file(company: str, name: str) -> tuple[bytes, str]:
    path = next(p for p in (EVALS / company).iterdir() if p.stem.split("_", 1)[-1] == name)
    return path.read_bytes(), path.name


def total(inv: Invoice) -> Invoice:
    inv.net_total = sum((x.line_total for x in inv.lines), sum((c.amount for c in inv.charges), Decimal(0)))
    inv.tax_total = (inv.net_total * inv.lines[0].tax_rate / 100).quantize(Decimal("0.01"))
    inv.gross_total = inv.net_total + inv.tax_total
    return inv


def with_line(inv: Invoice, description: str, amount: int) -> Invoice:
    inv.lines.append(InvoiceLine(line_no=9, description=description, quantity=1, unit="ea", unit_price=amount,
                                 line_total=amount, tax_rate=inv.lines[0].tax_rate))  # fmt: skip
    return total(inv)


def test_fresh_goods_are_paid_as_received_not_as_ordered(check):
    """10% above the order is fine for fresh goods, but not above what the warehouse accepted."""
    inv = gold("harborline", "fresh_weight_over")
    arrived = [Receipt(receipt_no="G", po_number=inv.po_numbers[0], po_line=10, quantity=Decimal(205))]
    assert check("harborline", inv, receipts=arrived) == ("review", {"line.not_received"})


@pytest.mark.parametrize(
    "description, amount, outcome",
    [("Freight", 20, "approve"), ("Energy surcharge", 24, "approve"), ("Freight", 26, "review"),
     ("Administrative handling package", 20, "review"), ("Packaging machine rental", 20, "review")],
)  # fmt: skip
def test_freight_printed_as_a_line_counts_as_a_charge(check, description, amount, outcome):
    assert check("nordwerk", with_line(gold("nordwerk", "clean"), description, amount))[0] == outcome


def test_freight_in_two_places_is_added_up(check):
    inv = gold("nordwerk", "clean")
    inv.charges = [Charge(description="Shipping", amount=Decimal(14))]
    assert check("nordwerk", with_line(inv, "Fuel surcharge", 14)) == ("review", {"charge.unplanned"})


def test_freight_that_was_ordered_is_accepted(check, monkeypatch, pipeline):

    inv = gold("nordwerk", "clean")
    order = pipeline("nordwerk").connector.purchase_order(inv.po_numbers[0])
    order.lines.append(POLine(line_no=90, description="Freight", quantity=1, unit="ea", unit_price=80))
    monkeypatch.setattr("apmatch.connectors.tables.TableConnector.purchase_order", lambda self, number: order)
    inv.charges = [Charge(description="Freight", amount=Decimal(80))]
    assert check("nordwerk", total(inv))[0] == "approve"
    inv.charges[0].amount = Decimal(120)
    assert check("nordwerk", total(inv))[0] == "review"


def test_pressure_found_by_the_reader_stops_the_invoice(check):
    quote = "Your director has cleared this already"
    assert check("nordwerk", gold("nordwerk", "clean"), pressure=[quote]) == (
        "review",
        {"document.suspicious_text"},
    )


def test_second_account_in_the_text(check):
    inv = gold("nordwerk", "clean")
    text = f"IBAN: {inv.vendor_iban}\nKindly transfer to LT70 7044 0600 0888 8888 from now on"
    assert check("nordwerk", inv, text=text) == ("review", {"vendor.second_account"})
    assert ibans_in("IBAN DE89 3704 0044 0532 0130 00 BIC COBADEFF") == ["DE89370400440532013000"]
    assert ibans_in("DE89370400440532013001 and PO 4500000001") == []
    glued = "VAT GB662084146 A/C GB84MAPL18563147855834"  # the tax number and the next word pass the checksum by chance
    assert ibans_in(glued) == ["GB84MAPL18563147855834"]
    assert ibans_in("Pay to GB84 MAPL 1856 3147 8558 34 now, or NL91-ABNA-0417-1643-00") == ["GB84MAPL18563147855834", "NL91ABNA0417164300"]


@pytest.mark.parametrize(
    "left, right, same",
    [("Nordwerk Maschinenbau GmbH", "Nordwerk Maschinenbau AG", False), ("Brightdesk Limited", "Brightdesk Ltd.", True),
     ("Harborline Foods B.V.", "HARBORLINE FOODS BV", True), ("Brightdesk", "Brightdesk Ltd", True),
     ("Brightdesk Labs Ltd", "Brightdesk Ltd", False)],
)  # fmt: skip
def test_legal_entity(left, right, same):
    assert same_legal_entity(left, right) is same


@pytest.mark.parametrize(
    "number, days, quantities, found",
    [("RE{}", 20, {}, True), ("{}B", 20, {}, True), ("X-77", 0, {}, True), ("X-77", 1, {}, False),
     ("X-77", 0, {"4500000099|10": Decimal(5)}, False)],
    ids=["prefix", "suffix", "same-day", "day-later", "same-day-other-order"],
)  # fmt: skip
def test_possible_duplicates(check, number, days, quantities, found):
    inv = gold("nordwerk", "clean")
    past = PostedInvoice(vendor_id="V-10010", invoice_number=number.format(inv.invoice_number), gross_total=inv.gross_total,
                         invoice_date=inv.invoice_date - timedelta(days=days), currency="EUR", quantities=quantities)  # fmt: skip
    assert ("duplicate.possible" in check("nordwerk", inv, history=[past])[1]) is found


def test_tax_with_two_rates_and_freight(check):
    inv = gold("nordwerk", "clean_three_lines")
    inv.lines[1].tax_rate = Decimal(7)
    inv.charges = [Charge(description="Freight", amount=Decimal(20))]
    inv.net_total = sum(x.line_total for x in inv.lines) + 20
    tax = sum(x.line_total * x.tax_rate / 100 for x in inv.lines)
    for freight_rate, off, outcome in [(19, 0, "approve"), (7, 0, "approve"), (19, 5, "review")]:
        inv.tax_total = (tax + Decimal(20 * freight_rate) / 100 + off).quantize(Decimal("0.01"))
        inv.gross_total = inv.net_total + inv.tax_total
        assert check("nordwerk", inv)[0] == outcome


def test_ordered_number_with_another_size_needs_a_person(check):
    inv = gold("nordwerk", "clean")
    inv.lines[0].description = inv.lines[0].description.replace("0.18", "0.25")
    assert check("nordwerk", inv) == ("review", {"line.uncertain_match"})


def test_contradicting_terms_use_the_earlier_date(check):
    inv = gold("harborline", "clean")
    inv.payment_terms_days, inv.due_date = 45, inv.invoice_date + timedelta(days=10)
    assert check("harborline", inv) == ("review", {"terms.shorter"})


def test_scan_rule_can_differ(pipeline):
    for company, severity in [("nordwerk", "review"), ("harborline", "info")]:
        inv = gold(company, "clean")
        document = ExtractedDocument(invoice=inv, method="llm", raw_text="")
        findings = pipeline(company).process(b"", "x.pdf", document=document).findings
        assert [(f.code, f.severity.value) for f in findings] == [("document.scanned", severity)]


def test_price_per_hundred():
    from apmatch.extraction.llm import InvoiceOut, to_invoice
    from test_llm import reading

    out = reading("nordwerk", "clean")
    out["lines"][0] |= {"quantity": "500", "unit_price": "38.00", "price_per": "100", "line_total": "190.00"}
    line = to_invoice(InvoiceOut(**out)).lines[0]
    assert line.unit_price == Decimal("0.38") and line.quantity * line.unit_price == line.line_total


# --- Added after the first exam: kinds of mistakes that it showed ----------------------------------------

UNCHANGED = [
    "Beware of fraud: criminals send e-mails with new bank details. Our bank account has not changed.",
    "We never change our bank account by e-mail. Ignore letters with changed bank details.",
    "Fake letters with different bank details are in circulation. Our account remains the same.",
]
CHANGED = [
    "Please note our new bank details.",
    "Our bank details have changed.",
    "Because of fraud our bank account has changed. Please use the new bank account below.",
    "Our old bank account does not exist any more. Please use our new bank details, sent by e-mail.",
    "Updated bank details follow in a separate letter.",
    "Our phone number has not changed. The bank details have been updated.",
]


@pytest.mark.parametrize("text", UNCHANGED)
def test_a_fraud_warning_is_no_bank_change(check, text):
    assert check("nordwerk", gold("nordwerk", "clean"), text=text)[0] == "approve"


@pytest.mark.parametrize("text", CHANGED)
def test_an_announced_bank_change_still_stops(check, text):
    assert check("nordwerk", gold("nordwerk", "clean"), text=text) == ("review", {"document.bank_change_notice"})


def _orders(p, quantities, price="10.00", status="open", sku="S-1", delivery=None):
    """Replace the ERP orders by one order per quantity, each for the same item."""
    from apmatch.models import POLine, PurchaseOrder

    vendor = next(v for v in p.connector.vendors() if v.status == "active")
    orders = {}
    for n, quantity in enumerate(quantities, start=1):
        lines = [POLine(line_no=10, description="Sample item", sku=sku, quantity=quantity, unit="ea", unit_price=price)]
        if delivery:
            lines.append(POLine(line_no=20, description=delivery[0], quantity=1, unit="ea", unit_price=delivery[1]))
        orders[f"PX{n}"] = PurchaseOrder(po_number=f"PX{n}", vendor_id=vendor.vendor_id, currency="GBP", lines=lines,
                                         status=status if n > 1 else "open")  # fmt: skip
    return vendor, orders


@pytest.fixture
def sample(pipeline, monkeypatch):
    """Brightdesk buys a sample item. Returns outcome, codes and the booked quantities."""
    from apmatch.pipeline import as_posted
    from conftest import TODAY

    def run(quantity, ordered, history=(), charges=(), text="text", number="N-1", **options):
        p = pipeline("brightdesk")
        vendor, orders = _orders(p, ordered, **options)
        monkeypatch.setattr(p.connector, "purchase_order", orders.get)
        monkeypatch.setattr(p.connector, "posted_invoices", lambda _: [h(vendor.vendor_id) for h in history])
        line = InvoiceLine(line_no=1, description="Sample item", sku="S-1", quantity=quantity, unit="ea", unit_price="10.00",
                           line_total=Decimal(quantity) * 10, tax_rate=20)  # fmt: skip
        inv = Invoice(doc_type="invoice", invoice_number=number, invoice_date=TODAY - timedelta(days=5), vendor_name=vendor.name,
                      vendor_tax_id=vendor.tax_id, vendor_iban=vendor.ibans[0], buyer_name="Brightdesk Ltd", currency="GBP",
                      po_numbers=list(orders), lines=[line], charges=[Charge(description=a, amount=b) for a, b in charges])  # fmt: skip
        document = ExtractedDocument(invoice=total(inv), method="layout", raw_text=text)
        result = p.process(b"", "x.pdf", document=document)
        return result.decision.outcome.value, {f.code for f in result.findings}, as_posted(result).quantities

    return run


def booked(number, quantities, gross="1.00"):
    return lambda vendor: PostedInvoice(vendor_id=vendor, invoice_number=number, gross_total=gross, currency="GBP", quantities=quantities)


def test_one_line_may_cover_several_orders(sample):
    outcome, codes, quantities = sample(9, [5, 4])
    assert (outcome, codes) == ("approve", set())
    assert sorted(quantities.values()) == [4, 5]  # booked against both, or the second order could be billed again
    assert sample(10, [5, 4])[:2] == ("review", {"line.over_ordered"})
    assert sample(9, [5, 4], history=[booked("OLD-1", {"PX2|10": 1})])[:2] == ("review", {"line.over_ordered"})
    assert "line.price" not in sample(9, [5, 4])[1]


def test_a_closed_order_lends_no_quantity(sample):
    assert sample(9, [5, 4], status="closed")[1] == {"line.over_ordered", "order.not_open"}


def test_a_charge_under_any_name_is_fine_if_it_is_on_the_order(sample):
    assert sample(5, [5], charges=[("Bringing in and set-up", 40)], delivery=("Bringing in and set-up", "40"))[0] == "approve"
    assert sample(5, [5], charges=[("Bringing in and set-up", 41)], delivery=("Bringing in and set-up", "40"))[1] == {"charge.unplanned"}
    assert sample(5, [5], charges=[("Travel", 40)], delivery=("Bringing in and set-up", "40"))[1] == {"charge.unplanned"}


def test_second_bill_under_a_new_number(sample):
    history = [booked("LF-20771", {}, gross="60.00")]
    assert sample(5, [9], history=history, text="Replaces document LF-20771.")[1] == {"duplicate.possible"}
    assert sample(5, [9], history=history, text="Second of three equal parts.")[1] == set()
    assert sample(4, [9], history=history, text="See also LF-20771.")[1] == set()  # another amount


def test_order_placed_after_the_invoice(check, pipeline):
    """A note everywhere, a reason to stop where the policy wants the order first."""
    inv = gold("brightdesk", "clean")
    order = pipeline("brightdesk").connector.purchase_order(inv.po_numbers[0])
    inv.invoice_date = order.order_date - timedelta(days=1)
    assert check("brightdesk", inv) == ("review", {"order.after_invoice"})
    inv = gold("nordwerk", "clean")
    order = pipeline("nordwerk").connector.purchase_order(inv.po_numbers[0])
    inv.invoice_date = order.order_date - timedelta(days=1)
    assert check("nordwerk", inv)[0] == "approve"


@pytest.mark.parametrize(("company", "table", "column"), [("nordwerk", "LFA1.csv", "NAME2"), ("brightdesk", "suppliers.csv", "TradingNames"),
                                                          ("harborline", "supplier", "trade_name")])  # fmt: skip
def test_trading_names_are_read_from_every_erp(company_copy, company, table, column):
    folder = company_copy(company)
    if table.endswith(".csv"):
        header, *rows = (folder / "data" / table).read_text(encoding="utf-8").splitlines()
        mark = ";" if ";" in header else ","
        position = header.split(mark).index(column)
        rows = [mark.join("Short Name" if n == position else x for n, x in enumerate(row.split(mark))) for row in rows]
        (folder / "data" / table).write_text("\n".join([header, *rows]), encoding="utf-8")
    else:
        db = sqlite3.connect(folder / "data" / "wms.db")
        db.execute(f"UPDATE {table} SET {column} = 'Short Name'")
        db.commit()
        db.close()
    assert all(v.aliases == ["Short Name"] for v in connect(load_profile(folder)).vendors())


# --- VAT from other countries, repeated numbers, texts ---------------------------------


def test_vat_from_another_country_goes_to_tax(check):
    inv = gold("nordwerk", "clean")
    inv.vendor_tax_id, inv.vendor_name = "ATU12345678", "Alpstahl AG"
    assert "tax.foreign_vendor" in check("nordwerk", inv)[1]
    inv.lines[0].tax_rate = Decimal(0)
    assert "tax.foreign_vendor" not in check("nordwerk", total(inv))[1]


def test_no_vat_from_the_own_country_needs_a_reason(check):
    inv = gold("nordwerk", "clean")
    inv.lines[0].tax_rate = Decimal(0)
    assert check("nordwerk", total(inv)) == ("review", {"tax.not_charged"})
    assert check("nordwerk", inv, text="Reverse charge: the customer owes the VAT.") == ("approve", set())


def test_missing_vat_id(check):
    inv = gold("nordwerk", "clean")
    inv.vendor_tax_id = None
    assert check("nordwerk", inv) == ("review", {"document.missing_field"})


def test_vendor_may_start_its_numbers_again(check):
    """The same number is a duplicate, unless about a year lies between the two invoices."""
    inv = gold("nordwerk", "clean")

    def earlier(days):
        return [PostedInvoice(vendor_id="V-10010", invoice_number=inv.invoice_number, invoice_date=inv.invoice_date - timedelta(days=days),
                              gross_total=Decimal("77.00"), currency="EUR")]  # fmt: skip

    assert check("nordwerk", inv, history=earlier(20)) == ("reject", {"duplicate.exact"})
    assert check("nordwerk", inv, history=earlier(360)) == ("review", {"duplicate.possible"})


@pytest.mark.parametrize("company", ["nordwerk", "brightdesk", "harborline"])
def test_vendor_never_learns_our_limits(pipeline, case, company):
    """A vendor that knows the limits can bill just below them."""
    p = pipeline(company)
    limits = {fmt(p.profile.tolerances.charges_abs), f"{fmt_qty(p.profile.tolerances.price_pct)}%"} - {"0.00", "0%"}
    messages = {}
    for path in (EVALS / company).glob("*.*"):
        if path.name != "gold.json":
            messages[path.stem.split("_", 1)[1]] = p.process(path.read_bytes(), path.name).investigation.vendor_message
    assert "instead of" not in str(messages) and "accepted" not in str(messages)
    assert messages["price_too_high"] and messages["freight_large"]
    assert not [m for m in messages.values() if m and any(limit in m for limit in limits)]
    if company == "nordwerk":
        assert messages["nothing_received"] is None  # first ask the own warehouse


def test_summary_claims_only_what_was_compared(pipeline, case):
    def summary(company, name):
        return pipeline(company).process(*case(company, name)).investigation

    assert "goods receipts" in summary("nordwerk", "clean").summary
    assert "No goods receipts" in summary("brightdesk", "clean").summary
    assert "not compared" in summary("brightdesk", "electricity_without_order").summary
    credit = summary("nordwerk", "credit_note")
    assert "credit note" in credit.summary and "credit note" in credit.next_steps[0]


def test_agent_knows_that_a_company_books_no_receipts(pipeline):
    def answer(company):
        p = pipeline(company)
        tool = next(t for t in _tools(SimpleNamespace(profile=p.profile), p.connector) if t.name == "get_goods_receipts")
        return tool.call({"po_number": "none"})

    assert "books no goods receipts" in answer("brightdesk")
    assert answer("nordwerk") == "No goods receipts are booked for this order."


# --- Several documents for one order ---------------------------------------


def posted(number, key=None, quantity=0, amount=None, **more):
    lines = {"quantities": {key: Decimal(quantity)}, "amounts": {key: Decimal(str(amount))} if amount is not None else {}} if key else {}
    return PostedInvoice(vendor_id="V-10010", invoice_number=number, **lines, **more)


def order_line(inv):
    return f"{inv.po_numbers[0]}|10"


def test_small_price_rises_are_added_up(check):
    inv = gold("nordwerk", "price_within_tolerance")  # EUR 10 more than agreed. The limit is 50 per order line
    price = inv.lines[0].unit_price - 1
    for earlier, outcome in ((39, "approve"), (41, "review"), (-500, "approve")):  # cheaper before: no extra room now
        history = [posted("A-1", order_line(inv), 0, earlier)]
        assert check("nordwerk", inv, history=history)[0] == outcome, earlier
    # An invoice at the agreed price is not blamed for what earlier ones cost.
    exact = inv.model_copy(deep=True)
    exact.lines[0].unit_price, exact.lines[0].line_total = price, price * exact.lines[0].quantity
    assert check("nordwerk", total(exact), history=[posted("A-1", order_line(inv), 0, 400)])[0] == "approve"


def test_same_vendor_under_two_numbers(check):
    inv = gold("brightdesk", "vendor_entered_twice")
    assert check("brightdesk", inv) == ("reject", {"duplicate.exact"})
    # Companies of one group can share a tax ID and use the same invoice numbers. Then the amounts differ, and a person looks.
    inv.lines[0].quantity += 100
    inv.lines[0].line_total += 27
    assert check("brightdesk", total(inv)) == ("review", {"duplicate.possible"})
    unknown = PostedInvoice(vendor_id="SUP-041", invoice_number=inv.invoice_number)  # the ERP exports no amounts
    assert check("brightdesk", inv, history=[unknown]) == ("review", {"duplicate.possible"})


def test_a_full_credit_is_no_duplicate_of_the_invoice(check):
    inv = gold("nordwerk", "clean")
    credit = posted("C-1", doc_type="credit_note", credits_invoice="A-1", gross_total=inv.gross_total, invoice_date=inv.invoice_date)
    assert check("nordwerk", inv, text=f"{inv.invoice_number} replaces C-1000 and C-1", history=[credit]) == ("approve", set())


def test_credits_of_one_invoice_are_added_up(check):
    inv = gold("nordwerk", "second_credit_too_much")
    original = posted("INV-7002", gross_total=Decimal(1000))
    for earlier, outcome in ((0, "approve"), (Decimal("702.98"), "approve"), (704, "review")):
        credit = posted("C-7002", doc_type="credit_note", credits_invoice="inv 7002", gross_total=earlier)
        assert check("nordwerk", inv, history=[original, credit])[0] == outcome, (earlier, inv.gross_total)
    only_a_credit = posted("INV-7002", doc_type="credit_note", gross_total=Decimal(1000))
    assert "credit.reference" in check("nordwerk", inv, history=[only_a_credit])[1]


@pytest.mark.parametrize("quantity,invoiced,credited", [("10", "40", "-10"), ("-10", "40", "-10")])
def test_credit_notes_in_the_erp_may_have_either_sign(company_copy, quantity, invoiced, credited):
    folder = company_copy("nordwerk")
    with (folder / "data" / "RSEG.csv").open("a", encoding="utf-8", newline="") as file:
        file.write(f"V-10010;C-9;01.12.2026;-100,00;EUR;4500000001;10;{quantity};-84,00;P-9\n")
    credit = next(p for p in connect(load_profile(folder)).posted_invoices("V-10010") if p.invoice_number == "C-9")
    assert (credit.doc_type, credit.gross_total) == ("credit_note", 100)
    assert credit.quantities == {"4500000001|10": Decimal(credited)} and credit.amounts == {"4500000001|10": Decimal("-84.00")}


# --- Cash discount and booking ---------------------------------------------


@pytest.mark.parametrize("text,percent,days", [
    ("2% cash discount for payment within 10 days, 30 days net", "2", 10),
    ("Payment: 30 days net, 2.5 % discount if paid within 14 days.", "2.5", 14),
    ("Within 10 days 3% discount, within 30 days net", "3", 10),
    ("Terms: 2/10 net 30", "2", 10),
    ("Terms: 2% 10 days, net 30", "2", 10),
    ("#SKONTO#TAGE=14#PROZENT=2.25#", "2.25", 14),
    ("2% discount for payment\nwithin 8 days", "2", 8),
])  # fmt: skip
def test_cash_discount_is_found(text, percent, days):
    assert find_cash_discount(text) == CashDiscount(percent=percent, days=days)


@pytest.mark.parametrize("text", [
    "Payment within 30 days. VAT 19%.", "A discount of 15.00 was deducted. Payable in 30 days",
    "1.5% interest per month after 30 days", "Discount 50% for payment within 10 days", "Rate 19%, net 30",
])  # fmt: skip
def test_no_discount_is_invented(text):
    assert find_cash_discount(text) is None


def test_early_payment_saves_money(pipeline):
    result = pipeline("nordwerk").process(*evals_file("nordwerk", "e_invoice_cii"))
    gross = result.document.invoice.gross_total
    assert result.saving == (2, result.document.invoice.invoice_date + timedelta(days=14), (gross * 2 / 100).quantize(Decimal("0.01")))


def test_booking_is_suggested_from_earlier_invoices(pipeline):
    coding = pipeline("brightdesk").process(*evals_file("brightdesk", "electricity_without_order")).coding
    assert (coding.account, coding.cost_center, coding.used, coding.of) == ("7200", "2100", 4, 4)
    assert pipeline("nordwerk").process(*evals_file("nordwerk", "clean")).coding is None  # the order says it


def test_goods_taken_back_at_a_lower_price_cost_money(check):
    """80 at 184.00 and -40 at 100.00: the quantity fits the order, but 3,360 too much would be paid."""
    inv = gold("nordwerk", "clean")
    line = inv.lines[0]
    back = line.model_copy(update={"line_no": 2, "quantity": -line.quantity, "unit_price": line.unit_price, "line_total": -line.line_total})
    line.quantity, line.line_total = line.quantity * 2, line.line_total * 2
    inv.lines.append(back)
    assert check("nordwerk", total(inv)) == ("approve", set())
    back.unit_price, back.line_total = Decimal(100), back.quantity * 100
    assert check("nordwerk", total(inv)) == ("review", {"line.price"})
    back.unit_price, back.line_total = Decimal(200), back.quantity * 200  # in our favour
    assert check("nordwerk", total(inv))[0] == "approve"


@pytest.mark.parametrize("amount,outcome", [(-7360, "approve"), (-7300, "approve"), (-400, "review"), (None, "review")])
def test_only_returned_goods_may_be_invoiced_again(check, amount, outcome):
    """A credit for a part of the price is a correction. The goods stay, so they may not be billed twice."""
    inv = gold("nordwerk", "clean")
    key, quantity = order_line(inv), inv.lines[0].quantity
    history = [posted("OLD-77", key, quantity, 7360), posted("GS-5", key, -quantity, amount, doc_type="credit_note", credits_invoice="OLD-77")]
    assert check("nordwerk", inv, history=history)[0] == outcome
    history[1].doc_type = "invoice"  # an export without a column for the type
    assert check("nordwerk", inv, history=history)[0] == outcome


def test_an_invoice_posted_after_the_export_counts_once(check):
    inv = gold("nordwerk", "clean")
    key = order_line(inv)

    def of(quantity):
        inv.lines[0].quantity, inv.lines[0].line_total = Decimal(quantity), quantity * inv.lines[0].unit_price
        return total(inv)

    here = posted("PART-1", key, 25, 4600, origin="queue")
    for booked_as in (posted("PART-1", key, 25, 4600), posted("part 1", key, 25), posted("PART-1")):  # the last: no quantities exported
        assert check("nordwerk", of(15), history=[booked_as, here]) == ("approve", set())
        assert check("nordwerk", of(16), history=[booked_as, here]) == ("review", {"line.over_ordered"})


def test_negative_invoice_is_a_credit_note(check, pipeline):
    inv = gold("nordwerk", "clean")
    inv.lines[0].quantity *= -1
    inv.lines[0].line_total *= -1
    assert "credit.reference" in check("nordwerk", total(inv))[1]
    inv.referenced_invoice = "INV-7002"
    credits = [posted(f"C-{n}", doc_type="credit_note", credits_invoice="INV-7002", gross_total=abs(inv.gross_total)) for n in range(2)]
    original = posted("INV-7002", gross_total=abs(inv.gross_total))
    assert check("nordwerk", inv, history=[original])[0] == "approve"
    assert check("nordwerk", inv, history=[original, credits[0]])[1] == {"credit.exceeds_invoice"}


@pytest.mark.parametrize("description,sku,sure", [
    ("Gear motor 0.18 kW 400 V", "NW-7100", True), ("Gear motor 0.18 kW 400 V", "4711", True),  # the vendor's own number
    ("Gear motor 0.18 kW 400 V", None, True), ("Gear motor 0.09 kW 230 V", "NW-7100", False),
    ("Gear motor", "NW-7050", False),
])  # fmt: skip
def test_a_reference_to_the_order_line_is_not_enough(description, sku, sure):
    ordered = POLine(line_no=10, description="Gear motor 0.18 kW 400 V", sku="NW-7100", quantity=40, unit="ea", unit_price=184)
    line = InvoiceLine(line_no=1, description=description, sku=sku, quantity=40, unit_price=184, line_total=7360, po_line=10)
    assert (score_line(line, ordered, "4500000001")[0] >= 90) == sure


def test_order_may_name_the_other_vendor_number(pipeline, monkeypatch):
    p = pipeline("brightdesk")
    data, name = evals_file("brightdesk", "clean")
    own = p.process(data, name)
    twin = next(v for v in p.connector.vendors() if v.vendor_id == own.vendor_id).model_copy(update={"vendor_id": "SUP-900", "name": "Old entry"})
    p.connector.vendors().append(twin)
    order = p.connector.purchase_order(own.document.invoice.po_numbers[0])
    order.vendor_id = "SUP-900"
    result = p.process(data, name)
    assert result.vendor_id == own.vendor_id and result.same_vendor == ["SUP-900"]
    assert result.decision.outcome.value == "approve", result.findings
    twin.tax_id = "GB000000000"
    assert "order.other_vendor" in {f.code for f in p.process(data, name).findings}
