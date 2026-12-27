"""Small language for writing exam cases: vendors, orders, deliveries, earlier invoices and the invoice itself.

    w = World("nordwerk")                                      # nordwerk, brightdesk or harborline
    v = w.vendor("V-20010", "Example GmbH", "DE123456788", country="DE", category="parts", terms=30)
    motor = w.item("NW-1", "EX-1", "Electric motor 2 kW", "ea", "184.00")      # price = agreed order price
    po = w.order(v, [(motor, 10)])                             # an open order; lines are numbered 10, 20, 30 ...
    w.receive(po, 10, 6, on=w.day(-20))                        # deliveries (needed at nordwerk and harborline)
    w.posted(v, "A-77", "1190.00", w.day(-30), [(po, 10, 5)])  # invoice that is already in the ERP
    doc = w.invoice(v, [po], [w.line(motor, 5)], number="A-81")
    w.case("motor_second_delivery", doc, "pay", why="...", rule="Goods receipt", style="grid")

Totals and tax are computed, so an invoice is correct unless you change it. See the docstrings for the options.
"""

from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from types import SimpleNamespace

from apmatch.models import Charge, Invoice, InvoiceLine

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))
ROUND = os.environ.get("EXAM_ROUND", "2")
PLACE = ROOT / "exam" / f"round{ROUND}"  # scenarios, invoices, answers, results

from exam.render import STYLES, Doc  # noqa: E402

TODAY = date(2026, 12, 15)
SETUP = {
    "nordwerk": SimpleNamespace(buyer="Nordwerk Maschinenbau GmbH", currency="EUR", tax="19", receipts=True, po="46000{:05d}"),
    "brightdesk": SimpleNamespace(buyer="Brightdesk Ltd", currency="GBP", tax="20", receipts=False, po="BD-{:04d}"),
    "harborline": SimpleNamespace(buyer="Harborline Foods B.V.", currency="EUR", tax="9", receipts=True, po="PO/26/{:04d}"),
}  # fmt: skip
_BANKS = {"DE": 18, "AT": 16, "GB": (4, 14), "NL": (4, 10), "ES": 20, "NO": 11, "CZ": 20, "IT": ("X", 22), "FR": 23, "PL": 24, "LT": 16, "DK": 14, "BE": 12, "SE": 20, "IE": (4, 14)}  # fmt: skip


def D(value: object) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def iban(country: str, account: str) -> str:
    """A valid IBAN (correct check digits) for this country code and account part (BBAN)."""
    digits = "".join(str(int(ch, 36)) for ch in f"{account}{country}00")
    return f"{country}{98 - int(digits) % 97:02d}{account}"


class World:
    def __init__(self, company: str) -> None:
        self.id, self.setup = company, SETUP[company]
        self.vendors: list[SimpleNamespace] = []
        self.orders: list[dict] = []
        self.lines: list[dict] = []
        self.goods: list[dict] = []
        self.posted_rows: list[dict] = []
        self.cases: list[dict] = []

    @staticmethod
    def day(offset: int) -> date:
        """A date relative to today (15 December 2026), e.g. day(-30)."""
        return TODAY + timedelta(days=offset)

    def vendor(self, id: str, name: str, tax_id: str, country: str = "DE", category: str = "parts", terms: int = 30,
               blocked: bool = False, aliases: str = "", account: str | None = None) -> SimpleNamespace:  # fmt: skip
        """Vendor master record. Without `account`, a valid IBAN is made up. `aliases` is a trading name."""
        if account is None:
            shape = _BANKS[country]
            seed = str(abs(sum(ord(ch) * 7919 ** (i % 5 + 1) for i, ch in enumerate(id + name)))) * 3
            if isinstance(shape, tuple):
                letters = "X" if shape[0] == "X" else "".join(ch for ch in name.upper() if "A" <= ch <= "Z")[:4].ljust(4, "B")
                account = iban(country, letters + seed[: shape[1]])
            else:
                account = iban(country, seed[:shape])
        v = SimpleNamespace(id=id, name=name, tax_id=tax_id, iban=account, category=category, terms=terms, blocked=blocked, aliases=aliases, email=f"billing@{id.lower()}.example")
        self.vendors.append(v)
        return v

    @staticmethod
    def item(sku: str, vendor_sku: str, name: str, unit: str, price: object) -> SimpleNamespace:
        return SimpleNamespace(sku=sku, vendor_sku=vendor_sku, name=name, unit=unit, price=D(price))

    def order(self, vendor, wanted: list[tuple], status: str = "open", currency: str | None = None, ordered: date | None = None, received: bool | None = None) -> str:
        """Place an order and return its number. `wanted`: (item, quantity) or (item, quantity, price).
        status: open, closed or cancelled. received=True books full delivery 12 days ago for every line."""
        number = self.setup.po.format(len(self.orders) + 1)
        self.orders.append({"po_number": number, "vendor_id": vendor.id, "currency": currency or self.setup.currency, "status": status,
                            "order_date": ordered or self.day(-45), "requester": "m.klein", "cost_center": "4200"})  # fmt: skip
        for n, (item, qty, *price) in enumerate(wanted, start=1):
            self.lines.append({"po_number": number, "line_no": n * 10, "sku": item.sku, "vendor_sku": item.vendor_sku, "description": item.name,
                               "quantity": D(qty), "unit": item.unit, "unit_price": D(price[0]) if price else item.price})  # fmt: skip
            if received:
                self.receive(number, n * 10, qty)
        return number

    def receive(self, po: str, line: int, qty: object, on: date | None = None) -> None:
        self.goods.append({"receipt_no": f"GR{len(self.goods) + 7001}", "po_number": po, "po_line": line, "quantity": D(qty), "received_on": on or self.day(-12)})

    def posted(self, vendor, number: str, gross: object, on: date, items: list[tuple[str, int, object]] | None = None, currency: str | None = None) -> None:
        """An invoice that is already booked. `items`: (order, order line, quantity) that it covered, if known."""
        for po, line, qty in items or [("", "", "")]:
            self.posted_rows.append({"vendor_id": vendor.id, "invoice_number": number, "invoice_date": on, "gross_total": D(gross),
                                     "currency": currency or self.setup.currency, "po_number": po, "po_line": line, "quantity": D(qty) if po else ""})  # fmt: skip

    def line(self, item, qty: object, price: object = None, unit: str | None = None, name: str | None = None, sku: str | None = "same",
             tax: object = None, per: int = 1, total: object = None) -> SimpleNamespace:  # fmt: skip
        """One printed invoice line. Defaults come from the item. `price` is per single unit of `unit`.
        per=100 prints the price "per 100". sku=None prints no item number. total= prints a wrong line total."""
        return SimpleNamespace(item=item, qty=D(qty), price=item.price if price is None else D(price), unit=item.unit if unit is None else unit,
                               name=name or item.name, sku=item.sku if sku == "same" else sku, tax=None if tax is None else D(tax), per=per, total=total)  # fmt: skip

    def invoice(self, vendor, orders: list[str], lines: list, number: str | None, issued: date | None = None, due: date | None = None,
                charges: list[tuple[str, object]] | None = None, credit_for: str | None = None, credit: bool = False, currency: str | None = None,
                net: object = None, tax: object = None, gross: object = None, vendor_name: str | None = None, vendor_tax_id: str | None = None,
                account: str | None = None, buyer: str | None = None, charge_tax: object = None, **printed) -> Doc:  # fmt: skip
        """The document. Everything not given is correct and taken from the vendor record.

        net, tax, gross: print this amount instead of the computed one. account="" prints no bank account.
        charges: [("Freight", 18)], negative for discounts. credit=True makes a credit note (amounts stay positive),
        credit_for names the original invoice. charge_tax: VAT rate of the charges if it is not the standard one.
        printed: intro="", notes=[...], small_print="", stamp="", terms="30 days net", vendor_address="",
        show_tax_per_line=False.
        """
        issued = issued or self.day(-6)
        standard = D(self.setup.tax)
        rows, per = [], {}
        for n, x in enumerate(lines, start=1):
            rows.append(InvoiceLine(line_no=n, description=x.name, sku=x.sku, quantity=x.qty, unit=x.unit or None, unit_price=x.price,
                                    line_total=cents(x.qty * x.price) if x.total is None else D(x.total), tax_rate=standard if x.tax is None else x.tax))  # fmt: skip
            if x.per != 1:
                per[n] = x.per
        extra = [Charge(description=a, amount=D(b)) for a, b in charges or []]
        computed = sum((x.line_total for x in rows), D(0)) + sum((x.amount for x in extra), D(0))
        net_total = computed if net is None else D(net)
        by_rate: dict[Decimal, Decimal] = {}
        for x in rows:
            by_rate[x.tax_rate] = by_rate.get(x.tax_rate, D(0)) + x.line_total
        rate = D(charge_tax) if charge_tax is not None else rows[0].tax_rate if len(by_rate) == 1 else standard
        for x in extra:
            by_rate[rate] = by_rate.get(rate, D(0)) + x.amount
        if net is not None:
            by_rate[rate] = by_rate.get(rate, D(0)) + net_total - computed
        tax_total = sum((cents(v * k / 100) for k, v in by_rate.items()), D(0)) if tax is None else D(tax)
        inv = Invoice(
            doc_type="credit_note" if credit else "invoice", invoice_number=number, invoice_date=issued,
            due_date=None if credit else due or issued + timedelta(days=vendor.terms), vendor_name=vendor_name or vendor.name,
            vendor_tax_id=vendor.tax_id if vendor_tax_id is None else vendor_tax_id or None, vendor_iban=vendor.iban if account is None else account or None,
            buyer_name=buyer or self.setup.buyer, po_numbers=orders, referenced_invoice=credit_for, currency=currency or self.setup.currency,
            lines=rows, charges=extra, net_total=net_total, tax_total=tax_total, gross_total=net_total + tax_total if gross is None else D(gross),
        )  # fmt: skip
        return Doc(inv, per=per, **printed)

    def case(self, name: str, doc: Doc, answer: str, why: str, rule: str, style: str, scan: str | None = None, hard: str = "") -> None:
        """answer: "pay" (nothing in the policy stands in the way) or "stop" (a person must act before payment).
        why: one or two sentences with the figures that prove the answer.
        rule: heading of the policy section that decides it. style: one of render.STYLES. scan: None, "good" or "poor".
        hard: what makes the case difficult, in a few words."""
        assert answer in ("pay", "stop"), name
        assert style in STYLES, f"{name}: unknown style {style}"
        assert scan in (None, "good", "poor"), name
        assert name not in {x["name"] for x in self.cases}, f"{name} is used twice"
        self.cases.append({"name": name, "doc": doc, "answer": answer, "why": why, "rule": rule, "style": style, "scan": scan, "hard": hard})
