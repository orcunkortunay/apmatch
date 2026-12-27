"""UN/CEFACT Cross Industry Invoice (CII), the second format of EN 16931. ZUGFeRD and Factur-X carry it inside a PDF."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from xml.etree.ElementTree import Element

from ..models import CashDiscount, Charge, Invoice, InvoiceLine
from .xml import CREDIT_NOTES, Rest, day, decimal, find, first, in_currency, number, text, unit_price


def _adjustments(node: Element | None) -> list[Charge]:
    """Charges, and discounts as negative amounts."""
    found = []
    for item in find(node, "SpecifiedTradeAllowanceCharge"):
        amount = number(item, "ActualAmount") or Decimal(0)
        is_charge = (text(item, "ChargeIndicator/Indicator") or "").lower() == "true"
        reason = text(item, "Reason") or ("Charge" if is_charge else "Discount")
        found.append(Charge(description=reason, amount=amount if is_charge else -amount))
    for item in find(node, "SpecifiedLogisticsServiceCharge"):  # freight in the "extended" profile
        found.append(Charge(description=text(item, "Description") or "Freight", amount=number(item, "AppliedAmount") or Decimal(0)))
    return found


def _date(node: Element | None, path: str) -> date | None:
    return day(text(node, f"{path}/DateTimeString", f"{path}/DateTime"))


def _tax_id(party: Element | None) -> str | None:
    """The VAT ID (VA). Otherwise the national tax number (FC)."""
    ids = {x.get("schemeID"): (x.text or "").strip() for x in find(party, "SpecifiedTaxRegistration/ID")}
    return ids.get("VA") or next((x for x in ids.values() if x), None)


def _cash_discount(terms: Element | None) -> CashDiscount | None:
    node = first(terms, "ApplicableTradePaymentDiscountTerms")
    period, percent = first(node, "BasisPeriodMeasure"), number(node, "CalculationPercent")
    if period is None or not percent or period.get("unitCode") != "DAY":
        return None
    return CashDiscount(percent=percent, days=int(decimal(period.text)))


def _line(index: int, node: Element) -> InvoiceLine:
    product, agreement = first(node, "SpecifiedTradeProduct"), first(node, "SpecifiedLineTradeAgreement")
    settlement, billed = first(node, "SpecifiedLineTradeSettlement"), first(node, "SpecifiedLineTradeDelivery/BilledQuantity")
    price = number(agreement, "NetPriceProductTradePrice/ChargeAmount")
    total = number(settlement, "SpecifiedTradeSettlementLineMonetarySummation/LineTotalAmount")
    if billed is None or price is None or total is None:
        raise ValueError(f"line {index} has no quantity, price or total")
    quantity = decimal(billed.text)
    price /= number(agreement, "NetPriceProductTradePrice/BasisQuantity") or 1
    reference = text(agreement, "BuyerOrderReferencedDocument/LineID")
    return InvoiceLine(
        line_no=index,
        description=text(product, "Name", "Description") or "",
        sku=text(product, "BuyerAssignedID", "SellerAssignedID"),
        quantity=quantity,
        unit=billed.get("unitCode"),
        unit_price=unit_price(quantity, price, total, sum((c.amount for c in _adjustments(settlement)), Decimal(0))),
        line_total=total,
        tax_rate=number(settlement, "ApplicableTradeTax/RateApplicablePercent"),
        po_number=text(agreement, "BuyerOrderReferencedDocument/IssuerAssignedID"),
        po_line=int(reference) if reference and reference.isdigit() else None,
    )


def parse(root: Element) -> tuple[Invoice, Rest]:
    document, trade = first(root, "ExchangedDocument"), first(root, "SupplyChainTradeTransaction")
    agreement, settlement = first(trade, "ApplicableHeaderTradeAgreement"), first(trade, "ApplicableHeaderTradeSettlement")
    seller, terms = first(agreement, "SellerTradeParty"), first(settlement, "SpecifiedTradePaymentTerms")
    totals = first(settlement, "SpecifiedTradeSettlementHeaderMonetarySummation")
    currency, type_code = text(settlement, "InvoiceCurrencyCode"), text(document, "TypeCode")
    lines = [_line(n, node) for n, node in enumerate(find(trade, "IncludedSupplyChainTradeLineItem"), start=1)]
    orders = [text(agreement, "BuyerOrderReferencedDocument/IssuerAssignedID"), *(line.po_number for line in lines)]
    account = "SpecifiedTradeSettlementPaymentMeans/PayeePartyCreditorFinancialAccount"
    invoice = Invoice(
        doc_type="credit_note" if type_code in CREDIT_NOTES else "invoice",
        invoice_number=text(document, "ID"),
        invoice_date=_date(document, "IssueDateTime"),
        due_date=_date(terms, "DueDateDateTime"),
        cash_discount=_cash_discount(terms),
        vendor_name=text(seller, "Name"),
        vendor_tax_id=_tax_id(seller),
        vendor_iban=text(settlement, f"{account}/IBANID", f"{account}/ProprietaryID"),
        buyer_name=text(agreement, "BuyerTradeParty/Name"),
        po_numbers=list(dict.fromkeys(x for x in orders if x)),
        referenced_invoice=text(settlement, "InvoiceReferencedDocument/IssuerAssignedID"),
        currency=currency,
        lines=lines,
        charges=_adjustments(settlement),
        net_total=number(totals, "TaxBasisTotalAmount"),
        tax_total=in_currency(totals, "TaxTotalAmount", currency),
        gross_total=number(totals, "GrandTotalAmount", "DuePayableAmount"),
    )
    return invoice, Rest(
        type_code, number(totals, "TotalPrepaidAmount"), number(totals, "RoundingAmount"), number(totals, "DuePayableAmount")
    )
