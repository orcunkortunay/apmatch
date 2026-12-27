"""UBL 2.1 e-invoices, the XML format behind Peppol BIS Billing and EN 16931. No model involved."""

from __future__ import annotations

from decimal import Decimal
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from ..models import Charge, ExtractedDocument, Invoice, InvoiceLine
from ..normalize import parse_date
from .errors import ExtractionError


def _local(element: Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _all(node: Element | None, path: str) -> list[Element]:
    nodes = [node] if node is not None else []
    for name in path.split("/"):
        nodes = [child for n in nodes for child in n if _local(child) == name]
    return nodes


def _text(node: Element | None, *paths: str) -> str | None:
    for path in paths:
        for found in _all(node, path):
            if found.text and found.text.strip():
                return found.text.strip()
    return None


def _number(node: Element | None, *paths: str) -> Decimal | None:
    value = _text(node, *paths)
    return Decimal(value) if value is not None else None


def read_ubl(data: bytes) -> ExtractedDocument:
    try:
        root = ElementTree.fromstring(data)
    except (ParseError, DefusedXmlException, ValueError) as exc:
        raise ExtractionError(f"The XML could not be parsed: {exc}") from exc
    kind = _local(root)
    if kind not in ("Invoice", "CreditNote"):
        raise ExtractionError(f"Expected a UBL Invoice or CreditNote, found <{kind}>.")
    try:
        invoice = _parse(root, credit=kind == "CreditNote")
    except (ArithmeticError, ValueError) as exc:
        raise ExtractionError(f"The e-invoice contains an invalid value: {exc}") from exc
    text = "\n".join(t.strip() for t in root.itertext() if t.strip())
    return ExtractedDocument(invoice=invoice, method="ubl", raw_text=text)


def _parse(root: Element, credit: bool) -> Invoice:
    seller = next(iter(_all(root, "AccountingSupplierParty/Party")), None)
    buyer = next(iter(_all(root, "AccountingCustomerParty/Party")), None)
    order = _text(root, "OrderReference/ID")
    names = ("PartyLegalEntity/RegistrationName", "PartyName/Name")
    lines = []
    for index, node in enumerate(_all(root, "CreditNoteLine" if credit else "InvoiceLine"), start=1):
        quantity_name = "CreditedQuantity" if credit else "InvoicedQuantity"
        quantity_node = next(iter(_all(node, quantity_name)), None)
        item = next(iter(_all(node, "Item")), None)
        price = _number(node, "Price/PriceAmount")
        total = _number(node, "LineExtensionAmount")
        if quantity_node is None or price is None or total is None:
            raise ValueError(f"line {index} has no quantity, price or total")
        reference = _text(node, "OrderLineReference/LineID")
        lines.append(
            InvoiceLine(
                line_no=index,
                description=_text(item, "Name", "Description") or "",
                sku=_text(item, "BuyersItemIdentification/ID", "SellersItemIdentification/ID"),
                quantity=Decimal(quantity_node.text or ""),
                unit=quantity_node.get("unitCode"),
                unit_price=price / (_number(node, "Price/BaseQuantity") or 1),
                line_total=total,
                tax_rate=_number(item, "ClassifiedTaxCategory/Percent"),
                po_number=_text(node, "OrderLineReference/OrderReference/ID"),
                po_line=int(reference) if reference and reference.isdigit() else None,
            )
        )
    charges = []
    for node in _all(root, "AllowanceCharge"):
        amount = _number(node, "Amount") or Decimal(0)
        is_charge = (_text(node, "ChargeIndicator") or "").lower() == "true"
        reason = _text(node, "AllowanceChargeReason") or ("Charge" if is_charge else "Discount")
        charges.append(Charge(description=reason, amount=amount if is_charge else -amount))
    issued, due = _text(root, "IssueDate"), _text(root, "DueDate", "PaymentMeans/PaymentDueDate")
    orders = list(dict.fromkeys(x for x in [order, *(line.po_number for line in lines)] if x))
    return Invoice(
        doc_type="credit_note" if credit or _text(root, "InvoiceTypeCode") == "381" else "invoice",
        invoice_number=_text(root, "ID"),
        invoice_date=parse_date(issued) if issued else None,
        due_date=parse_date(due) if due else None,
        vendor_name=_text(seller, *names),
        vendor_tax_id=_text(seller, "PartyTaxScheme/CompanyID"),
        vendor_iban=_text(root, "PaymentMeans/PayeeFinancialAccount/ID"),
        buyer_name=_text(buyer, *names),
        po_numbers=orders,
        referenced_invoice=_text(root, "BillingReference/InvoiceDocumentReference/ID"),
        currency=_text(root, "DocumentCurrencyCode"),
        lines=lines,
        charges=charges,
        net_total=_number(root, "LegalMonetaryTotal/TaxExclusiveAmount"),
        tax_total=_number(root, "TaxTotal/TaxAmount"),
        gross_total=_number(
            root, "LegalMonetaryTotal/TaxInclusiveAmount", "LegalMonetaryTotal/PayableAmount"
        ),
    )
