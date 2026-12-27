"""Draw invoices as PDF in three different layouts, or write them as e-invoices: UBL, CII, or a PDF with CII inside."""

from __future__ import annotations

import io
import re
from decimal import Decimal
from textwrap import wrap
from xml.sax.saxutils import escape

import pypdfium2
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from apmatch.models import Invoice

WIDTH, HEIGHT = A4


def money(value: Decimal | None) -> str:
    return "" if value is None else f"{value:,.2f}"


def quantity(value: Decimal) -> str:
    return f"{value:,.3f}".rstrip("0").rstrip(".")


def price(value: Decimal) -> str:
    places = max(2, -value.normalize().as_tuple().exponent)
    return f"{value:,.{places}f}"


def rate(value: Decimal | None) -> str:
    return "" if value is None else f"{quantity(value)}%"


def _text(c: Canvas, x: float, y: float, text: str, size: float = 9, bold: bool = False, right: bool = False) -> None:
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    (c.drawRightString if right else c.drawString)(x, y, text)


def _table(c: Canvas, inv: Invoice, y: float, columns: list[tuple[str, float, bool, object]], ruled: bool, top: float) -> float:
    def header(at: float) -> float:
        if ruled:
            c.setFillGray(0.9)
            c.rect(40, at - 5, WIDTH - 80, 16, stroke=0, fill=1)
            c.setFillGray(0)
        for title, x, right, _ in columns:
            _text(c, x, at, title, 8.5, True, right)
        return at - 18

    y = header(y)
    for line in inv.lines:
        if y < 130:
            c.showPage()
            y = header(top)
        extra = 0
        for title, x, right, value in columns:
            text = value(line) or ""
            if title in ("Description", "Details"):
                first, *more = wrap(text, 38) or [""]
                _text(c, x, y, first)
                for n, part in enumerate(more, start=1):
                    _text(c, x, y - 11 * n, part)
                extra = 11 * len(more)
            else:
                _text(c, x, y, text, right=right)
        if ruled:
            c.setLineWidth(0.3)
            c.line(40, y - extra - 5, WIDTH - 40, y - extra - 5)
        y -= 17 + extra
    return y


def _totals(c: Canvas, inv: Invoice, y: float, labels: tuple[str, str, str], prefix: str = "") -> float:
    rates = {line.tax_rate for line in inv.lines}
    tax_label = labels[1] + (f" {rate(next(iter(rates)))}" if len(rates) == 1 and None not in rates else "")
    rows = [(x.description, x.amount) for x in inv.charges]
    rows += [(labels[0], inv.net_total), (tax_label, inv.tax_total), (labels[2], inv.gross_total)]
    for label, value in rows:
        if value is None:
            continue
        final = label == labels[2]
        _text(c, 380, y, label, 9.5 if final else 9, final)
        _text(c, WIDTH - 45, y, prefix + money(value), 9.5 if final else 9, final, right=True)
        y -= 15
    return y


def _notes(c: Canvas, notes: list[str], y: float) -> None:
    for note in notes:
        for part in wrap(note, 95):
            _text(c, 45, y, part, 8.5)
            y -= 11
        y -= 4


def _account_label(inv: Invoice) -> str:
    """Accounts outside Europe have no IBAN."""
    return "IBAN" if (inv.vendor_iban or "")[:2].isalpha() else "Bank account"


def classic(inv: Invoice, notes: list[str], details: dict | None = None) -> bytes:
    """Letterhead, 'Label: value' lines, ruled table."""
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=A4, invariant=1)
    credit = inv.doc_type == "credit_note"
    _text(c, 45, 790, inv.vendor_name or "", 17, True)
    _text(c, WIDTH - 45, 790, "CREDIT NOTE" if credit else "INVOICE", 13, True, right=True)
    extra = details or {}
    _text(c, 45, 776, extra.get("vendor_address", ""), 8)
    y = 750
    _text(c, 45, y, "Bill to:")
    _text(c, 100, y, inv.buyer_name or "")
    for n, part in enumerate(extra.get("buyer_address", "").split(", "), start=1):
        _text(c, 100, y - 14 * n, part)
    facts = [
        ("Credit note no" if credit else "Invoice no", inv.invoice_number),
        ("Credit note date" if credit else "Invoice date", inv.invoice_date and inv.invoice_date.strftime("%d.%m.%Y")),
        ("Due date", inv.due_date and inv.due_date.strftime("%d.%m.%Y")),
        ("Purchase order", ", ".join(inv.po_numbers)), ("Original invoice", inv.referenced_invoice),
        ("Delivery note", extra.get("delivery_note")), ("Supply date", extra.get("supply_date") and extra["supply_date"].strftime("%d.%m.%Y")),
        ("Currency", inv.currency), ("VAT ID", inv.vendor_tax_id),
    ]  # fmt: skip
    for label, value in facts:
        if value:
            _text(c, 340, y, f"{label}: {value}")
            y -= 14
    y = _table(c, inv, y - 24, [
        ("Pos", 45, False, lambda x: str(x.line_no)), ("Item no", 72, False, lambda x: x.sku),
        ("Description", 160, False, lambda x: x.description), ("Qty", 370, True, lambda x: quantity(x.quantity)),
        ("Unit", 380, False, lambda x: x.unit), ("Unit price", 460, True, lambda x: price(x.unit_price)),
        ("VAT %", 497, True, lambda x: rate(x.tax_rate)), ("Amount", WIDTH - 45, True, lambda x: money(x.line_total)),
    ], True, 780)  # fmt: skip
    y = _totals(c, inv, y - 10, ("Net total", "VAT", "Total due"))
    if inv.vendor_iban:
        _text(c, 45, y - 12, f"{_account_label(inv)}: {inv.vendor_iban}")
    _notes(c, notes, y - 34)
    c.save()
    return buffer.getvalue()


def modern(inv: Invoice, notes: list[str], details: dict | None = None) -> bytes:
    """Labels above their values, no table lines, currency in front of amounts, long date."""
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=A4, invariant=1)
    credit = inv.doc_type == "credit_note"
    extra = details or {}
    _text(c, 45, 785, "Credit note" if credit else "Invoice", 22, True)
    if extra.get("vendor_address"):
        _text(c, 45, 30, f"{inv.vendor_name}, {extra['vendor_address']}", 7.5)
    blocks = [
        [("From", inv.vendor_name), ("Invoice to", inv.buyer_name)],
        [("Credit note number" if credit else "Invoice number", inv.invoice_number),
         ("Date of issue", inv.invoice_date and inv.invoice_date.strftime("%d %B %Y")),
         ("Payment due", inv.due_date and inv.due_date.strftime("%d %B %Y"))],
        [("PO number", ", ".join(inv.po_numbers)), ("VAT number", inv.vendor_tax_id), ("Refers to invoice", inv.referenced_invoice)],
        [("Delivery note", extra.get("delivery_note")), ("Supply date", extra.get("supply_date") and extra["supply_date"].strftime("%d %B %Y"))],
    ]  # fmt: skip
    y = 745
    for block in blocks:
        x = 45
        for label, value in block:
            if value:
                _text(c, x, y, label, 8)
                _text(c, x, y - 13, value, 10, True)
                x += 260 if len(block) == 2 else 175
        y -= 42 if any(value for _, value in block) else 0
    y = _table(c, inv, y - 8, [
        ("Description", 45, False, lambda x: x.description), ("SKU", 245, False, lambda x: x.sku),
        ("Quantity", 370, True, lambda x: quantity(x.quantity) + (f" {x.unit}" if x.unit else "")),
        ("Rate", 435, True, lambda x: price(x.unit_price)), ("Tax", 475, True, lambda x: rate(x.tax_rate)),
        ("Total", WIDTH - 45, True, lambda x: money(x.line_total)),
    ], False, 780)  # fmt: skip
    y = _totals(c, inv, y - 14, ("Subtotal", "Tax", "Amount due"), f"{inv.currency} " if inv.currency else "")
    if inv.vendor_iban:
        _text(c, 45, y - 12, "Bank account", 8)
        _text(c, 45, y - 25, inv.vendor_iban, 10)
    _notes(c, notes, y - 48)
    c.save()
    return buffer.getvalue()


def compact(inv: Invoice, notes: list[str], details: dict | None = None) -> bytes:
    """Two-column label/value list, no item numbers in their own column header style, ISO dates."""
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=A4, invariant=1)
    credit = inv.doc_type == "credit_note"
    _text(c, 45, 800, "CREDIT MEMO" if credit else "TAX INVOICE", 11, True)
    extra = details or {}
    for x, address in [(335, extra.get("vendor_address", "")), (450, extra.get("buyer_address", ""))]:
        for n, part in enumerate(address.split(", ")):
            _text(c, x, 778 - 11 * n, part, 7.5)
    facts = [
        ("Supplier", inv.vendor_name), ("Tax ID", inv.vendor_tax_id), ("Customer", inv.buyer_name),
        ("Credit note number" if credit else "Invoice #", inv.invoice_number),
        ("Date", inv.invoice_date and inv.invoice_date.isoformat()), ("Pay by", inv.due_date and inv.due_date.isoformat()),
        ("Your order", " and ".join(inv.po_numbers)), ("Credits invoice", inv.referenced_invoice),
        ("Delivery note", extra.get("delivery_note")), ("Supply date", extra.get("supply_date") and extra["supply_date"].isoformat()),
        ("Currency", inv.currency), (_account_label(inv), inv.vendor_iban),
    ]  # fmt: skip
    y = 778
    for label, value in facts:
        if value:
            _text(c, 45, y, label, 9, True)
            _text(c, 150, y, value)
            y -= 13
    y = _table(c, inv, y - 16, [
        ("Code", 45, False, lambda x: x.sku), ("Details", 140, False, lambda x: x.description),
        ("UoM", 335, False, lambda x: x.unit), ("Units", 400, True, lambda x: quantity(x.quantity)),
        ("Price", 455, True, lambda x: price(x.unit_price)), ("VAT", 490, True, lambda x: rate(x.tax_rate)),
        ("Net", WIDTH - 45, True, lambda x: money(x.line_total)),
    ], False, 790)  # fmt: skip
    y = _totals(c, inv, y - 8, ("Total excl. VAT", "Total VAT", "Total incl. VAT"))
    _notes(c, notes, y - 20)
    c.save()
    return buffer.getvalue()


UNIT_CODES = {"ea": "C62", "kg": "KGM", "h": "HUR", "m": "MTR", "case": "CS", "month": "MON", "l": "LTR", "day": "DAY"}


def ubl(inv: Invoice, notes: list[str], details: dict | None = None) -> bytes:
    credit = inv.doc_type == "credit_note"
    root, line_tag, qty_tag = ("CreditNote", "CreditNoteLine", "CreditedQuantity") if credit else ("Invoice", "InvoiceLine", "InvoicedQuantity")

    def tag(name: str, value: object, attributes: str = "") -> str:
        return "" if value in (None, "") else f"<cbc:{name}{attributes}>{escape(str(value))}</cbc:{name}>"

    def wrapper(name: str, body: str) -> str:
        return f"<cac:{name}>{body}</cac:{name}>" if body else ""

    def party(name: str | None, tax_id: str | None = None) -> str:
        tax = wrapper("PartyTaxScheme", tag("CompanyID", tax_id) + wrapper("TaxScheme", tag("ID", "VAT")))
        return wrapper("Party", tax + wrapper("PartyLegalEntity", tag("RegistrationName", name)))

    cur = f' currencyID="{inv.currency}"'
    body = tag("ID", inv.invoice_number) + tag("IssueDate", inv.invoice_date) + ("" if credit else tag("DueDate", inv.due_date))
    body += "" if credit else tag("InvoiceTypeCode", "380")
    body += "".join(tag("Note", n) for n in notes) + tag("DocumentCurrencyCode", inv.currency)
    body += wrapper("OrderReference", tag("ID", next(iter(inv.po_numbers), None)))
    body += wrapper("BillingReference", wrapper("InvoiceDocumentReference", tag("ID", inv.referenced_invoice)))
    body += wrapper("AccountingSupplierParty", party(inv.vendor_name, inv.vendor_tax_id))
    body += wrapper("AccountingCustomerParty", party(inv.buyer_name))
    body += wrapper("PaymentMeans", wrapper("PayeeFinancialAccount", tag("ID", inv.vendor_iban)))
    for charge in inv.charges:
        flag = "true" if charge.amount > 0 else "false"
        body += wrapper("AllowanceCharge", tag("ChargeIndicator", flag) + tag("AllowanceChargeReason", charge.description) + tag("Amount", abs(charge.amount), cur))
    body += wrapper("TaxTotal", tag("TaxAmount", inv.tax_total, cur))
    body += wrapper("LegalMonetaryTotal", tag("TaxExclusiveAmount", inv.net_total, cur) + tag("TaxInclusiveAmount", inv.gross_total, cur) + tag("PayableAmount", inv.gross_total, cur))
    for x in inv.lines:
        code = UNIT_CODES.get((x.unit or "").lower(), x.unit)
        item = tag("Name", x.description) + wrapper("SellersItemIdentification", tag("ID", x.sku))
        item += wrapper("ClassifiedTaxCategory", tag("Percent", x.tax_rate))
        reference = wrapper("OrderLineReference", tag("LineID", x.po_line)) if x.po_line else ""
        body += wrapper(line_tag, tag("ID", x.line_no) + tag(qty_tag, x.quantity, f' unitCode="{code}"' if code else "")
                        + tag("LineExtensionAmount", x.line_total, cur) + reference + wrapper("Item", item)
                        + wrapper("Price", tag("PriceAmount", x.unit_price, cur)))  # fmt: skip
    ns = "urn:oasis:names:specification:ubl:schema:xsd"
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<{root} xmlns="{ns}:{root}-2" xmlns:cac="{ns}:CommonAggregateComponents-2"'
        f' xmlns:cbc="{ns}:CommonBasicComponents-2">{body}</{root}>\n'
    ).encode()


def cii(inv: Invoice, notes: list[str], details: dict | None = None) -> bytes:
    """The other format of EN 16931. Element names and order follow the official examples of the European Commission."""

    def tag(name: str, value: object, attributes: str = "") -> str:
        return "" if value in (None, "") else f"<ram:{name}{attributes}>{escape(str(value))}</ram:{name}>"

    def wrap_in(name: str, *body: str, space: str = "ram") -> str:
        inner = "".join(body)
        return f"<{space}:{name}>{inner}</{space}:{name}>" if inner else ""

    def day(name: str, value: object) -> str:
        return f'<ram:{name}><udt:DateTimeString format="102">{value:%Y%m%d}</udt:DateTimeString></ram:{name}>' if value else ""

    def vat(percent: Decimal | None) -> str:
        return wrap_in("ApplicableTradeTax", tag("TypeCode", "VAT"), tag("CategoryCode", "S" if percent else "K"), tag("RateApplicablePercent", percent))

    lines = []
    for x in inv.lines:
        code = UNIT_CODES.get((x.unit or "").lower(), x.unit)
        lines.append(wrap_in(
            "IncludedSupplyChainTradeLineItem",
            wrap_in("AssociatedDocumentLineDocument", tag("LineID", x.line_no)),
            wrap_in("SpecifiedTradeProduct", tag("SellerAssignedID", x.sku), tag("Name", x.description)),
            wrap_in("SpecifiedLineTradeAgreement", wrap_in("NetPriceProductTradePrice", tag("ChargeAmount", x.unit_price))),
            wrap_in("SpecifiedLineTradeDelivery", tag("BilledQuantity", x.quantity, f' unitCode="{code}"')),
            wrap_in("SpecifiedLineTradeSettlement", vat(x.tax_rate),
                    wrap_in("SpecifiedTradeSettlementLineMonetarySummation", tag("LineTotalAmount", x.line_total))),
        ))  # fmt: skip
    charges = "".join(
        wrap_in("SpecifiedTradeAllowanceCharge",
                f"<ram:ChargeIndicator><udt:Indicator>{str(c.amount > 0).lower()}</udt:Indicator></ram:ChargeIndicator>",
                tag("ActualAmount", abs(c.amount)), tag("Reason", c.description))
        for c in inv.charges
    )  # fmt: skip
    discount = inv.cash_discount and wrap_in(
        "ApplicableTradePaymentDiscountTerms", tag("BasisPeriodMeasure", inv.cash_discount.days, ' unitCode="DAY"'),
        tag("CalculationPercent", inv.cash_discount.percent),
    )  # fmt: skip
    goods = sum((x.line_total for x in inv.lines), Decimal(0))
    body = wrap_in(
        "ExchangedDocument", tag("ID", inv.invoice_number), tag("TypeCode", "381" if inv.doc_type == "credit_note" else "380"),
        day("IssueDateTime", inv.invoice_date), *(wrap_in("IncludedNote", tag("Content", n)) for n in notes), space="rsm",
    )  # fmt: skip
    body += wrap_in(
        "SupplyChainTradeTransaction", *lines,
        wrap_in("ApplicableHeaderTradeAgreement",
                wrap_in("SellerTradeParty", tag("Name", inv.vendor_name),
                        wrap_in("SpecifiedTaxRegistration", tag("ID", inv.vendor_tax_id, ' schemeID="VA"'))),
                wrap_in("BuyerTradeParty", tag("Name", inv.buyer_name)),
                wrap_in("BuyerOrderReferencedDocument", tag("IssuerAssignedID", next(iter(inv.po_numbers), None)))),
        "<ram:ApplicableHeaderTradeDelivery/>",
        wrap_in("ApplicableHeaderTradeSettlement", tag("InvoiceCurrencyCode", inv.currency),
                wrap_in("SpecifiedTradeSettlementPaymentMeans", tag("TypeCode", "58"),
                        wrap_in("PayeePartyCreditorFinancialAccount", tag("IBANID", inv.vendor_iban))),
                charges,
                wrap_in("SpecifiedTradePaymentTerms", day("DueDateDateTime", inv.due_date), discount or ""),
                wrap_in("SpecifiedTradeSettlementHeaderMonetarySummation", tag("LineTotalAmount", goods),
                        tag("TaxBasisTotalAmount", inv.net_total), tag("TaxTotalAmount", inv.tax_total, f' currencyID="{inv.currency}"'),
                        tag("GrandTotalAmount", inv.gross_total), tag("DuePayableAmount", inv.gross_total)),
                wrap_in("InvoiceReferencedDocument", tag("IssuerAssignedID", inv.referenced_invoice))),
        space="rsm",
    )  # fmt: skip
    context = "<ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>urn:cen.eu:en16931:2017</ram:ID></ram:GuidelineSpecifiedDocumentContextParameter>"
    ns = "urn:un:unece:uncefact:data:standard"
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rsm:CrossIndustryInvoice xmlns:rsm="{ns}:CrossIndustryInvoice:100"'
        f' xmlns:ram="{ns}:ReusableAggregateBusinessInformationEntity:100" xmlns:udt="{ns}:UnqualifiedDataType:100">'
        f"<rsm:ExchangedDocumentContext>{context}</rsm:ExchangedDocumentContext>{body}</rsm:CrossIndustryInvoice>\n"
    ).encode()


def hybrid(inv: Invoice, notes: list[str], details: dict | None = None, page: Invoice | None = None) -> bytes:
    """A PDF with the data inside, as in ZUGFeRD and Factur-X. `page`: what the page shows, if it is not the same."""
    pdf = pypdfium2.PdfDocument(classic(page or inv, notes, details))
    pdf.new_attachment("factur-x.xml").set_data(cii(inv, notes))
    buffer = io.BytesIO()
    pdf.save(buffer)
    pdf.close()
    # The time and the random ID would make every run write other files.
    fixed = re.sub(rb"/CreationDate\(D:\d{14}\)", b"/CreationDate(D:20261209120000)", buffer.getvalue())
    return re.sub(rb"/ID\[<\w{32}><\w{32}>\]", b"/ID[<" + b"0" * 32 + b"><" + b"0" * 32 + b">]", fixed)


LAYOUTS = {"classic": classic, "modern": modern, "compact": compact, "ubl": ubl, "cii": cii, "hybrid": hybrid}
