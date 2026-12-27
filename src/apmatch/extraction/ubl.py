"""UBL 2.1 e-invoices, the XML format behind Peppol BIS Billing."""

from __future__ import annotations

from decimal import Decimal
from xml.etree.ElementTree import Element

from ..models import Charge, Invoice, InvoiceLine
from .xml import CREDIT_NOTES, Rest, day, decimal, find, first, in_currency, name_of, number, text, unit_price


def _adjustments(node: Element) -> list[Charge]:
    """Charges, and discounts as negative amounts."""
    found = []
    for item in find(node, "AllowanceCharge"):
        amount = number(item, "Amount") or Decimal(0)
        is_charge = (text(item, "ChargeIndicator") or "").lower() == "true"
        reason = text(item, "AllowanceChargeReason") or ("Charge" if is_charge else "Discount")
        found.append(Charge(description=reason, amount=amount if is_charge else -amount))
    return found


def _tax_id(party: Element | None) -> str | None:
    """The VAT ID. Otherwise the national tax number, which German invoices may name first."""
    ids = [(text(x, "TaxScheme/ID"), text(x, "CompanyID")) for x in find(party, "PartyTaxScheme")]
    return next((value for scheme, value in ids if value and (scheme or "").upper() == "VAT"), None) or next(
        (value for _, value in ids if value), None
    )


def parse(root: Element) -> tuple[Invoice, Rest]:
    credit = name_of(root) == "CreditNote"
    type_code = text(root, "CreditNoteTypeCode" if credit else "InvoiceTypeCode")
    seller, buyer = first(root, "AccountingSupplierParty/Party"), first(root, "AccountingCustomerParty/Party")
    currency = text(root, "DocumentCurrencyCode")
    names = ("PartyLegalEntity/RegistrationName", "PartyName/Name")
    lines = []
    for index, node in enumerate(find(root, "CreditNoteLine" if credit else "InvoiceLine"), start=1):
        billed, item = first(node, "CreditedQuantity" if credit else "InvoicedQuantity"), first(node, "Item")
        price, total = number(node, "Price/PriceAmount"), number(node, "LineExtensionAmount")
        if billed is None or price is None or total is None:
            raise ValueError(f"line {index} has no quantity, price or total")
        quantity = decimal(billed.text)
        price /= number(node, "Price/BaseQuantity") or 1
        reference = text(node, "OrderLineReference/LineID")
        lines.append(
            InvoiceLine(
                line_no=index,
                description=text(item, "Name", "Description") or "",
                sku=text(item, "BuyersItemIdentification/ID", "SellersItemIdentification/ID"),
                quantity=quantity,
                unit=billed.get("unitCode"),
                unit_price=unit_price(quantity, price, total, sum((c.amount for c in _adjustments(node)), Decimal(0))),
                line_total=total,
                tax_rate=number(item, "ClassifiedTaxCategory/Percent"),
                po_number=text(node, "OrderLineReference/OrderReference/ID"),
                po_line=int(reference) if reference and reference.isdigit() else None,
            )
        )
    orders = [text(root, "OrderReference/ID"), *(line.po_number for line in lines)]
    invoice = Invoice(
        doc_type="credit_note" if credit or type_code in CREDIT_NOTES else "invoice",
        invoice_number=text(root, "ID"),
        invoice_date=day(text(root, "IssueDate")),
        due_date=day(text(root, "DueDate", "PaymentMeans/PaymentDueDate")),
        vendor_name=text(seller, *names),
        vendor_tax_id=_tax_id(seller),
        vendor_iban=text(root, "PaymentMeans/PayeeFinancialAccount/ID"),
        buyer_name=text(buyer, *names),
        po_numbers=list(dict.fromkeys(x for x in orders if x)),
        referenced_invoice=text(root, "BillingReference/InvoiceDocumentReference/ID"),
        currency=currency,
        lines=lines,
        charges=_adjustments(root),
        net_total=number(root, "LegalMonetaryTotal/TaxExclusiveAmount"),
        tax_total=in_currency(root, "TaxTotal/TaxAmount", currency),
        gross_total=number(root, "LegalMonetaryTotal/TaxInclusiveAmount", "LegalMonetaryTotal/PayableAmount"),
    )
    total = first(root, "LegalMonetaryTotal")
    # The root <CreditNote> says enough: its type code is always one for credit notes.
    return invoice, Rest(
        None if credit else type_code, number(total, "PrepaidAmount"), number(total, "PayableRoundingAmount"), number(total, "PayableAmount")
    )
