"""Draw exam invoices. None of these eight styles is used by the practice invoices in demo/."""

from __future__ import annotations

import io
import random
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from textwrap import wrap

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.pdfgen.canvas import Canvas

from apmatch.models import Invoice


@dataclass
class Doc:
    """What is printed. `invoice` holds the true values, the rest is how the page shows them."""

    invoice: Invoice
    per: dict[int, int] = field(default_factory=dict)  # line number -> the price is for this many units
    intro: str = ""  # text between the header and the table
    notes: list[str] = field(default_factory=list)  # under the totals
    small_print: str = ""  # tiny grey text at the bottom of the page
    stamp: str = ""  # large tilted text over the page
    terms: str = ""  # printed payment terms, e.g. "30 days net"
    vendor_address: str = ""
    show_tax_per_line: bool = True


@dataclass(frozen=True)
class Style:
    title: str
    credit: str
    labels: tuple[str, ...]  # number, date, due, order, original invoice, currency, tax ID, bank
    totals: tuple[str, str, str]
    columns: str  # n=position s=item number d=description q=quantity u=unit p=price t=tax a=amount
    heads: dict[str, str]
    dates: str
    comma: bool = False  # 1.234,50 instead of 1,234.50
    page: tuple[float, float] = A4
    font: str = "Helvetica"
    accent: str = "#000000"
    facts: str = "right"  # right, left, bar (one row across the page) or table
    bill_to: str = "Bill to"
    bank_at: str = "bottom"  # bottom or facts
    boxed: bool = False
    symbol: bool = False


STYLES: dict[str, Style] = {
    "letter": Style("Invoice", "Credit note", ("Our invoice", "Dated", "Payable by", "Your order no.", "Credit for invoice", "Currency", "VAT reg. no.", "Please pay to"),
                    ("Goods value", "Value added tax", "Total to pay"), "dqupta", {"d": "Description of goods", "q": "Quantity", "u": "Unit", "p": "Unit price", "t": "VAT", "a": "Value"},
                    "%d %b %Y", font="Times-Roman", facts="left", bill_to="To"),
    "grid": Style("INVOICE", "CREDIT NOTE", ("Document no.", "Document date", "Due", "PO ref.", "Original doc.", "Curr.", "Tax no.", "IBAN"),
                  ("Net amount", "Tax amount", "Gross amount"), "nsdqupta", {"n": "#", "s": "Material", "d": "Text", "q": "Qty", "u": "UM", "p": "Price", "t": "Tax", "a": "Amount"},
                  "%Y-%m-%d", facts="table", bill_to="Sold to", bank_at="facts", boxed=True),
    "continental": Style("INVOICE", "CREDIT NOTE", ("Invoice no.", "Invoice date", "Payment date", "Order no.", "Ref. invoice", "Currency", "VAT ID no.", "Bank details"),
                         ("Total net", "VAT", "Total gross"), "nsdqupa", {"n": "Pos.", "s": "Art. no.", "d": "Designation", "q": "Quantity", "u": "Unit", "p": "Price/unit", "a": "Total"},
                         "%d.%m.%Y", comma=True, facts="right", bill_to="Customer"),
    "band": Style("Invoice", "Credit", ("Invoice ID", "Issued", "Due date", "Customer PO", "Relates to", "Currency", "VAT", "Account"),
                  ("Subtotal", "VAT", "Balance due"), "dsqpta", {"d": "Item", "s": "Code", "q": "Qty", "p": "Unit cost", "t": "VAT %", "a": "Line total"},
                  "%B %d, %Y", accent="#1f4e79", facts="bar", bill_to="Billed to", symbol=True),
    "us": Style("INVOICE", "CREDIT MEMO", ("Invoice #", "Invoice date", "Due date", "P.O. #", "Applies to", "Currency", "Tax reg.", "Remit to account"),
                ("Subtotal", "Sales tax", "TOTAL"), "qusdpa", {"q": "QTY", "u": "UOM", "s": "ITEM", "d": "DESCRIPTION", "p": "PRICE EACH", "a": "EXTENDED"},
                "%b %d, %Y", page=LETTER, font="Courier", facts="right", bill_to="BILL TO", symbol=True),
    "service": Style("Fee note", "Credit note", ("Reference", "Date", "Payment due", "Purchase order", "Crediting", "Currency", "VAT number", "Bank account"),
                     ("Fees", "VAT", "Total fees payable"), "dqupta", {"d": "Services rendered", "q": "Units", "u": "Basis", "p": "Rate", "t": "VAT", "a": "Fee"},
                     "%d %B %Y", accent="#5b2c6f", facts="left", bill_to="Client"),
    "dense": Style("TAX INVOICE", "ADJUSTMENT NOTE", ("Inv", "Inv date", "Due", "PO", "Orig inv", "Cur", "VAT", "A/C"),
                   ("Taxable", "VAT amt", "Invoice total"), "nsdqupta", {"n": "Ln", "s": "SKU", "d": "Product", "q": "Shipped", "u": "U/M", "p": "Net price", "t": "V%", "a": "Ext."},
                   "%d-%b-%Y", font="Courier", facts="table", bill_to="Consignee / invoice to", bank_at="facts"),
    "boxed": Style("Sales invoice", "Sales credit", ("Sales invoice", "Posting date", "Pay before", "Buyer order", "Corrects", "Currency", "Seller VAT", "Beneficiary account"),
                   ("Sum excl. VAT", "Sum VAT", "Sum incl. VAT"), "sdqupta", {"s": "Article", "d": "Article name", "q": "Delivered", "u": "Per", "p": "Price", "t": "VAT", "a": "Sum"},
                   "%d.%m.%Y", accent="#7b3f00", facts="right", bill_to="Buyer", boxed=True, comma=True),
}  # fmt: skip
SYMBOLS = {"EUR": "€", "GBP": "£", "USD": "$"}
_BOLD = {"Helvetica": "Helvetica-Bold", "Times-Roman": "Times-Bold", "Courier": "Courier-Bold"}
_WIDTHS = {"n": 24, "s": 88, "d": 0, "q": 52, "u": 40, "p": 66, "t": 36, "a": 70}
_RIGHT = set("qpta")


def _swap(text: str, comma: bool) -> str:
    return text.translate(str.maketrans(",.", ".,")) if comma else text


def draw(doc: Doc, style_name: str) -> bytes:
    s, inv = STYLES[style_name], doc.invoice
    credit = inv.doc_type == "credit_note"
    width, height = s.page
    left, right = 45, width - 45
    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=s.page, invariant=1)
    size = 8 if s.font == "Courier" else 9

    def text(x: float, y: float, value: object, bold: bool = False, points: float = size, align_right: bool = False, color=black) -> None:
        c.setFillColor(color)
        c.setFont(_BOLD[s.font] if bold else s.font, points)
        (c.drawRightString if align_right else c.drawString)(x, y, str(value))
        c.setFillColor(black)

    def number(value: Decimal, places: int = 2) -> str:
        exact = max(places, -value.normalize().as_tuple().exponent)
        return _swap(f"{value:,.{exact}f}", s.comma)

    def quantity(value: Decimal) -> str:
        return _swap(f"{value:,.3f}".rstrip("0").rstrip("."), s.comma)

    def money(value: Decimal) -> str:
        return (SYMBOLS.get(inv.currency or "", "") if s.symbol else "") + number(value)

    def day(value: date | None) -> str | None:
        return value and value.strftime(s.dates)

    def percent(value: Decimal | None) -> str:
        return "" if value is None else f"{quantity(value)}%"

    # Header
    accent = HexColor(s.accent)
    y = height - 50
    if s.facts == "bar":
        c.setFillColor(accent)
        c.rect(0, height - 75, width, 75, stroke=0, fill=1)
        text(left, y + 4, inv.vendor_name or "", True, 15, color=white)
        text(right, y + 4, s.credit if credit else s.title, False, 17, True, white)
        y -= 48
    else:
        text(left, y, inv.vendor_name or "", True, 15, color=accent)
        text(right, y, s.credit if credit else s.title, True, 14, True, accent)
        y -= 14
        if doc.vendor_address:
            text(left, y, doc.vendor_address, points=7.5)
        y -= 26
    values = [inv.invoice_number, day(inv.invoice_date), day(inv.due_date), ", ".join(inv.po_numbers), inv.referenced_invoice,
              inv.currency, inv.vendor_tax_id, inv.vendor_iban if s.bank_at == "facts" else None]  # fmt: skip
    facts = [(a, b) for a, b in zip(s.labels, values, strict=True) if b]
    if doc.terms:
        facts.insert(min(3, len(facts)), ("Terms", doc.terms))
    text(left, y, s.bill_to, True, 8)
    text(left, y - 13, inv.buyer_name or "")
    if s.facts == "right":
        at = y
        for label, value in facts:
            text(width / 2 + 25, at, label, points=8)
            text(right, at, value, True, align_right=True)
            at -= 13
        y = min(at, y - 30)
    elif s.facts == "left":
        at = y - 38
        for label, value in facts:
            text(left, at, f"{label}:")
            text(left + 115, at, value)
            at -= 12.5
        y = at
    elif s.facts == "bar":
        at, x = y - 40, left
        for i, (label, value) in enumerate(facts):
            if i and i % 4 == 0:
                at, x = at - 32, left
            text(x, at, label, points=7, color=HexColor("#666666"))
            text(x, at - 12, value, True, 8.5)
            x += (right - left) / 4
        y = at - 26
    else:
        at = y - 34
        for i, (label, value) in enumerate(facts):
            x = left if i % 2 == 0 else width / 2
            c.setLineWidth(0.4)
            c.rect(x, at - 4, (right - left) / 2, 15)
            text(x + 4, at, label, points=7)
            text(x + 78, at, value, True, 8)
            if i % 2:
                at -= 15
        y = at - (15 if len(facts) % 2 else 0)
    y -= 14
    for part in wrap(doc.intro, 95):
        text(left, y, part)
        y -= 12
    y -= 10 if doc.intro else 4

    # Lines
    columns = [k for k in s.columns if k != "t" or doc.show_tax_per_line and any(x.tax_rate is not None for x in inv.lines)]
    used = sum(_WIDTHS[k] for k in columns)
    spans, x = {}, left
    for k in columns:
        w = _WIDTHS[k] or right - left - used
        spans[k] = (x, x + w)
        x += w
    letters = max(12, int((spans["d"][1] - spans["d"][0] - 6) / (size * (0.61 if s.font == "Courier" else 0.52))))

    def header(at: float) -> float:
        if s.boxed or s.facts == "bar":
            c.setFillColor(HexColor("#e6e6e6"))
            c.rect(left, at - 5, right - left, 16, stroke=0, fill=1)
        for k in columns:
            a, b = spans[k]
            text(b - 3 if k in _RIGHT else a + 3, at, s.heads[k], True, size - 0.5, k in _RIGHT)
        c.setLineWidth(0.6)
        c.line(left, at - 5, right, at - 5)
        return at - 18

    y = header(y)
    for line in inv.lines:
        if y < 150:
            text(right, 40, f"Page {c.getPageNumber()}", points=7, align_right=True)
            c.showPage()
            y = header(height - 60)
        per = doc.per.get(line.line_no, 1)
        cells = {
            "n": line.line_no, "s": line.sku or "", "q": quantity(line.quantity), "u": line.unit or "", "t": percent(line.tax_rate),
            "p": number(line.unit_price * per) + (f" /{per}" if per != 1 else ""), "a": number(line.line_total),
        }  # fmt: skip
        parts = wrap(line.description, letters) or [""]
        for k in columns:
            a, b = spans[k]
            if k == "d":
                for n, part in enumerate(parts):
                    text(a + 3, y - 11 * n, part)
            else:
                text(b - 3 if k in _RIGHT else a + 3, y, cells[k], align_right=k in _RIGHT)
        if "u" not in columns and line.unit:
            text(spans["d"][0] + 3, y - 11 * len(parts), f"Unit: {line.unit}", points=7)
            parts.append("")
        y -= 11 * (len(parts) - 1) + 6
        if s.boxed:
            c.setLineWidth(0.3)
            c.line(left, y, right, y)
        y -= 11

    # Totals
    y -= 6
    rows: list[tuple[str, Decimal | None]] = []
    for x in inv.charges:  # a long label takes several rows, the amount stands next to the last one
        parts = wrap(x.description, 30) or [""]
        rows += [(part, None) for part in parts[:-1]] + [(parts[-1], x.amount)]
    if inv.net_total is not None:
        rows.append((s.totals[0], inv.net_total))
    rates = sorted({x.tax_rate for x in inv.lines if x.tax_rate is not None})
    if inv.tax_total is not None:
        label = s.totals[1] + (f" {percent(rates[0])}" if len(rates) == 1 else f" ({', '.join(map(percent, rates))})" if rates else "")
        rows.append((label, inv.tax_total))
    if inv.gross_total is not None:
        rows.append((s.totals[2] + ("" if s.symbol else f" {inv.currency or ''}"), inv.gross_total))
    if y < 60 + 14 * len(rows) + 14 * len(doc.notes) + 40:
        c.showPage()
        y = height - 70
    for i, (label, value) in enumerate(rows):
        final = i == len(rows) - 1
        if final:
            c.line(width / 2 + 25, y + 11, right, y + 11)
        text(width / 2 + 25, y, label, final)
        if value is not None:
            text(right - 3, y, money(value), final, align_right=True)
        y -= 15
    y -= 8
    if inv.vendor_iban and s.bank_at == "bottom":
        text(left, y, f"{s.labels[7]}: {inv.vendor_iban}")
        y -= 18
    for note in doc.notes:
        for part in wrap(note, 100 if s.font != "Courier" else 88):
            text(left, y, part)
            y -= 11.5
        y -= 4
    at = 34 + 7 * len(wrap(doc.small_print, 150))
    for part in wrap(doc.small_print, 150):
        text(left, at, part, points=5.5, color=HexColor("#777777"))
        at -= 7
    if doc.stamp:
        c.saveState()
        c.translate(width / 2 - 60, height / 2 - 60)
        c.rotate(18)
        c.setFillColor(HexColor("#b03030"), alpha=0.45)
        c.setFont("Helvetica-Bold", 26)
        c.drawString(0, 0, doc.stamp)
        c.restoreState()
    c.save()
    return buffer.getvalue()


def scan(pdf: bytes, quality: str, seed: int) -> bytes:
    """Print and scan: a slightly tilted, noisy picture without any text layer."""
    import pypdfium2
    from PIL import Image, ImageFilter

    dpi, tilt, blur, noise, jpeg = {"good": (170, 0.5, 0.4, 0.06, 80), "poor": (105, 1.6, 0.7, 0.16, 45)}[quality]
    rng = random.Random(seed)
    pages = []
    document = pypdfium2.PdfDocument(pdf)
    for page in document:
        image = page.render(scale=dpi / 72).to_pil().convert("L")
        image = image.rotate(rng.choice([-1, 1]) * tilt, resample=Image.Resampling.BICUBIC, fillcolor=250)
        image = image.filter(ImageFilter.GaussianBlur(blur))
        grain = Image.frombytes("L", image.size, rng.randbytes(image.width * image.height))
        pages.append(Image.blend(image, grain, noise))
    document.close()
    out = io.BytesIO()
    # A fixed date keeps the file identical from run to run.
    from time import gmtime

    pages[0].save(out, "PDF", resolution=dpi, quality=jpeg, save_all=True, append_images=pages[1:], creationDate=gmtime(0), modDate=gmtime(0))
    return out.getvalue()
