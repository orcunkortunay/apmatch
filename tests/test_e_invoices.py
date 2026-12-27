"""UBL, CII and PDFs with data inside. The files are written by demo/render.py, and changed here where that is the point."""

from __future__ import annotations

import io
import re
from datetime import date
from decimal import Decimal

import pypdfium2
import pytest
from render import cii, classic, hybrid, ubl

from apmatch.checks import _CREDIT_HEADING, _dates_in, _numbers_in
from apmatch.extraction import ExtractionError
from apmatch.extraction.hybrid import read_hybrid
from apmatch.extraction.xml import read_xml
from apmatch.models import CashDiscount, Charge
from test_rules import gold, total


def codes(result):
    return {f.code for f in result.findings}


@pytest.fixture
def invoice():
    inv = gold("nordwerk", "clean")
    inv.charges = [Charge(description="Freight", amount=Decimal("18.00"))]
    return total(inv)


@pytest.mark.parametrize("write", [ubl, cii])
def test_both_formats_carry_the_same_invoice(write, invoice):
    invoice.cash_discount = CashDiscount(percent=2, days=14)
    read = read_xml(write(invoice, ["A note"]))
    wanted = invoice.model_dump(exclude={"lines", "cash_discount"})
    assert read.invoice.model_dump(exclude={"lines", "cash_discount"}) == wanted
    assert [(x.quantity, x.unit_price, x.line_total) for x in read.invoice.lines] == [
        (x.quantity, x.unit_price, x.line_total) for x in invoice.lines
    ]
    assert "A note" in read.raw_text  # small print is checked in e-invoices, too
    assert read.invoice.cash_discount == (invoice.cash_discount if write is cii else None)


@pytest.mark.parametrize("write", [ubl, cii])
def test_credit_note(write, invoice):
    invoice.doc_type, invoice.referenced_invoice = "credit_note", "INV-7001"
    read = read_xml(write(invoice, [])).invoice
    assert (read.doc_type, read.referenced_invoice) == ("credit_note", "INV-7001")


def line_discount(amount: str) -> bytes:
    allowance = (
        "<ram:SpecifiedTradeAllowanceCharge><ram:ChargeIndicator><udt:Indicator>false</udt:Indicator></ram:ChargeIndicator>"
        f"<ram:ActualAmount>{amount}</ram:ActualAmount></ram:SpecifiedTradeAllowanceCharge>"
        "<ram:SpecifiedTradeSettlementLineMonetarySummation>"
    )
    inv = gold("nordwerk", "clean")
    inv.lines[0].line_total -= 100
    return cii(inv, []).replace(b"<ram:SpecifiedTradeSettlementLineMonetarySummation>", allowance.encode(), 1)


def test_discount_on_a_line_lowers_the_price_that_is_compared():
    line = read_xml(line_discount("100.00")).invoice.lines[0]
    assert line.unit_price * line.quantity == line.line_total
    line = read_xml(line_discount("90.00")).invoice.lines[0]  # does not add up: the check of the sums has to see it
    assert line.unit_price * line.quantity != line.line_total


def test_vat_total_in_a_second_currency(invoice):
    text = cii(invoice, []).decode()
    twice = text.replace("<ram:TaxTotalAmount", '<ram:TaxTotalAmount currencyID="SEK">9.99</ram:TaxTotalAmount><ram:TaxTotalAmount', 1)
    assert read_xml(twice.encode()).invoice.tax_total == invoice.tax_total


def test_down_payment_goes_to_a_person(pipeline):
    text = cii(gold("nordwerk", "clean"), []).decode()
    paid = text.replace("<ram:DuePayableAmount>", "<ram:TotalPrepaidAmount>500.00</ram:TotalPrepaidAmount><ram:DuePayableAmount>")
    result = pipeline("nordwerk").process(paid.encode(), "x.xml")
    assert codes(result) == {"extraction.warning"} and "500.00" in result.findings[0].message


@pytest.mark.parametrize("data", [
    b"<html/>", b"<Invoice", b'<?xml version="1.0" encoding="nonsense"?><Invoice/>',
    b'<!DOCTYPE x [<!ENTITY a "b">]><Invoice>&a;</Invoice>', cii(gold("nordwerk", "clean"), []).replace(b">40<", b">forty<"),
])  # fmt: skip
def test_unusable_files_are_refused(data):
    with pytest.raises(ExtractionError):
        read_xml(data)


def test_attached_files_are_not_read_as_text(invoice):
    text = cii(invoice, []).decode()
    extra = "<ram:AttachmentBinaryObject>SECRETBASE64</ram:AttachmentBinaryObject><ram:SellerTradeParty>"
    assert "SECRETBASE64" not in read_xml(text.replace("<ram:SellerTradeParty>", extra).encode()).raw_text


# --- PDF with data inside --------------------------------------------------


def attach(pdf: bytes, xml: bytes, name: str = "factur-x.xml") -> bytes:
    document, buffer = pypdfium2.PdfDocument(pdf), io.BytesIO()
    document.new_attachment(name).set_data(xml)
    document.save(buffer)
    return buffer.getvalue()


def test_data_inside_a_pdf_needs_no_model(pipeline, case):
    result = pipeline("nordwerk").process(*case("nordwerk", "factur_x"))
    assert result.document.method == "hybrid" and not result.findings


def test_document_types(pipeline):
    text = cii(gold("nordwerk", "clean"), []).decode()
    for code, kind, warned in (("380", "invoice", 0), ("389", "invoice", 0), ("81", "credit_note", 0), ("532", "credit_note", 0),
                               ("325", "invoice", 1), ("384", "invoice", 1), ("386", "invoice", 1), ("999", "invoice", 1)):  # fmt: skip
        read = read_xml(text.replace("<ram:TypeCode>380<", f"<ram:TypeCode>{code}<").encode())
        assert (read.invoice.doc_type, len(read.warnings)) == (kind, warned), code


@pytest.mark.parametrize("write,tag", [(ubl, "cbc:PayableAmount"), (cii, "ram:DuePayableAmount")])
def test_another_amount_is_asked_for(pipeline, write, tag):
    data = write(gold("nordwerk", "clean"), []).decode()
    changed = re.sub(rf"(<{tag}[^>]*>)[^<]+", r"\g<1>12000.00", data)
    if changed == data:  # the sample writer leaves it out in UBL
        changed = data.replace("</cac:LegalMonetaryTotal>", f'<{tag} currencyID="EUR">12000.00</{tag}></cac:LegalMonetaryTotal>')
    assert changed != data
    result = pipeline("nordwerk").process(changed.encode(), "x.xml")
    assert codes(result) == {"extraction.warning"} and "12,000.00" in result.findings[0].message


@pytest.mark.parametrize("ending", ["Z", "+01:00", "T10:00:00"])
def test_dates_with_a_time_zone(ending, invoice):
    data = re.sub(rb"(<cbc:IssueDate>[^<]+)", rb"\g<1>" + ending.encode(), ubl(invoice, []))
    assert read_xml(data).invoice.invoice_date == invoice.invoice_date


def test_vat_id_wins_over_the_national_tax_number(invoice):
    text = ubl(invoice, []).decode()
    national = "<cac:PartyTaxScheme><cbc:CompanyID>37/302/30168</cbc:CompanyID><cac:TaxScheme><cbc:ID>FC</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>"
    assert "<cac:PartyTaxScheme>" in text
    first = text.replace("<cac:PartyTaxScheme>", national + "<cac:PartyTaxScheme>", 1)
    assert read_xml(first.encode()).invoice.vendor_tax_id == invoice.vendor_tax_id


@pytest.mark.parametrize("amount", ["NaN", "1_000", "1e30", "Infinity", "9" * 40])
def test_strange_amounts(amount, invoice):
    with pytest.raises(ExtractionError):
        read_xml(re.sub(rb"(<ram:GrandTotalAmount>)[^<]+", rb"\g<1>" + amount.encode(), cii(invoice, [])))


@pytest.mark.parametrize("change", ["quantity", "iban", "number"])
def test_page_and_data_must_agree(pipeline, change):
    """A fraudster can show one thing to people and another to programs."""
    inv = gold("nordwerk", "clean")
    page = inv.model_copy(deep=True)
    if change == "quantity":
        page.lines[0].quantity -= 1
        total(page)
    elif change == "iban":
        page.vendor_iban = "AT611904300234573201"
    else:
        page.invoice_number = "OTHER-1"
    result = pipeline("nordwerk").process(hybrid(inv, [], page=page), "x.pdf")
    assert "document.two_versions" in codes(result)
    assert result.decision.outcome.value != "approve" and result.investigation.vendor_message is None
    if change == "iban":
        assert "vendor.second_account" in codes(result)


@pytest.mark.parametrize("change", [
    {"currency": "USD"}, {"buyer_name": "Suedwerk Handels AG"}, {"vendor_name": "Quickparts Trading Ltd"},
    {"invoice_date": date(2025, 3, 4)}, {"doc_type": "credit_note"}, {"description": "Consulting services, no goods"},
], ids=lambda c: next(iter(c)))  # fmt: skip
def test_page_says_something_else_in_words(pipeline, change):
    inv = gold("nordwerk", "clean")
    page = inv.model_copy(deep=True, update={k: v for k, v in change.items() if k != "description"})
    if "description" in change:
        page.lines[0].description = change["description"]
    assert "document.two_versions" in codes(pipeline("nordwerk").process(hybrid(inv, [], page=page), "x.pdf"))


@pytest.mark.parametrize("printed", ["184,00 19 4 600,00", "184.00 19 4'600.00", "184,00 19 4\u202f600,00", "4.600,00", "4,600.00", "4600.00"])
def test_thousands_are_written_in_many_ways(printed):
    assert Decimal(4600) in _numbers_in(printed)


@pytest.mark.parametrize("text", ["9 Dec 2026", "09.12.2026", "9. December 2026", "December 9, 2026", "12/09/2026", "9/12/26", "2026-12-09", "09-Dec-2026"])
def test_dates_are_written_in_many_ways(text):
    assert date(2026, 12, 9) in _dates_in(f"Date {text} Terms 30 days")


@pytest.mark.parametrize("line,headed", [
    ("Hartmann GmbH CREDIT NOTE", True), ("Credit note no. C-17", True), ("Credit Note: 4711", True),
    ("Returned goods are settled by credit note", False), ("We will send you a credit note for returned goods.", False),
])  # fmt: skip
def test_only_a_heading_makes_a_credit_note(line, headed):
    assert bool(_CREDIT_HEADING.search(f"Invoice\n{line}\nTotal 5")) == headed


def test_page_without_text_cannot_be_compared(pipeline):
    blank = pypdfium2.PdfDocument.new()
    blank.new_page(595, 842)
    buffer = io.BytesIO()
    blank.save(buffer)
    result = pipeline("nordwerk").process(attach(buffer.getvalue(), cii(gold("nordwerk", "clean"), [])), "x.pdf")
    assert "document.scanned" in codes(result)


def test_data_without_lines_and_other_attachments_are_ignored():
    inv = gold("nordwerk", "clean")
    pdf, data = classic(inv, []), cii(inv, [])
    minimum = re.sub(rb"<ram:IncludedSupplyChainTradeLineItem>.*</ram:IncludedSupplyChainTradeLineItem>", b"", data)
    document, note = read_hybrid(attach(pdf, minimum))
    assert document is None and "no lines" in note
    document, note = read_hybrid(attach(pdf, b"<x/>"))
    assert document is None and "could not be used" in note
    assert read_hybrid(attach(pdf, data, "terms.xml")) == (None, "") == read_hybrid(pdf)
