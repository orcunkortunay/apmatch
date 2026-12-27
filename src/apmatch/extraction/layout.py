"""Offline PDF reader: finds labels and table columns by their position on the page.

It handles tidy, digitally created invoices and lets the project run without an API key. It does not
read scans or unusual layouts. When something is missing it says so instead of guessing.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import pdfplumber

from ..config import LayoutConfig
from ..models import Charge, ExtractedDocument, Invoice, InvoiceLine
from ..normalize import currency_code, parse_date, parse_decimal
from .errors import ExtractionError

LABELS: dict[str, list[str]] = {
    "invoice_number": ["invoice number", "invoice no", "invoice #", "invoice ref", "credit note number", "credit note no"],
    "invoice_date": ["invoice date", "date of issue", "issue date", "issued", "credit note date", "date"],
    "due_date": ["due date", "payment due", "pay by"],
    "payment_terms": ["payment terms", "terms"],
    "vendor_name": ["from", "supplier", "seller"],
    "buyer_name": ["bill to", "billed to", "invoice to", "customer", "sold to"],
    "vendor_tax_id": ["vat id", "vat no", "vat number", "vat reg no", "tax id", "ein"],
    "vendor_iban": ["iban", "bank account", "account number"],
    "po_numbers": ["purchase order", "po number", "po no", "po #", "your order", "order no", "order number"],
    "referenced_invoice": ["original invoice", "credits invoice", "refers to invoice"],
    "currency": ["currency"],
    "net_total": ["net total", "total net", "subtotal", "sub total", "total excl. vat", "total excl. tax", "net amount"],
    "tax_total": ["total vat", "vat amount", "vat", "sales tax", "tax"],
    "gross_total": ["total due", "gross total", "amount due", "total incl. vat", "total incl. tax", "grand total", "total credit", "total"],
}  # fmt: skip
CHARGE_LABELS = ["freight", "shipping", "delivery", "carriage", "surcharge", "fuel surcharge", "handling", "packaging",
                 "insurance", "discount", "expedite fee"]  # fmt: skip
COLUMNS: dict[str, list[str]] = {
    "line_no": ["#", "pos", "line", "no"],
    "sku": ["item no", "item", "sku", "part no", "article", "code", "product code"],
    "description": ["description", "details", "service", "item description", "product"],
    "quantity": ["qty", "quantity", "units", "hours"],
    "unit": ["unit", "uom", "per"],
    "unit_price": ["unit price", "price", "rate", "price each"],
    "tax_rate": ["vat %", "tax %", "vat", "tax"],
    "line_total": ["amount", "total", "line total", "net amount", "net"],
}
AMOUNTS = ("net_total", "tax_total", "gross_total")
DATES = ("invoice_date", "due_date")


@dataclass
class Segment:
    text: str
    x0: float
    x1: float
    top: float
    size: float


Row = list[Segment]


def _rows(page: Any) -> list[Row]:
    """Words on one baseline, with neighbouring words merged into cells."""
    words = page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=False)
    lines: list[list[dict]] = []
    for word in sorted(words, key=lambda w: (w["bottom"], w["x0"])):
        if lines and abs(lines[-1][0]["bottom"] - word["bottom"]) <= 2.5:
            lines[-1].append(word)
        else:
            lines.append([word])
    rows = []
    for line in lines:
        row: Row = []
        for word in sorted(line, key=lambda w: w["x0"]):
            if row and word["x0"] - row[-1].x1 <= max(3.2, 0.45 * word["size"]):
                row[-1].text += " " + word["text"]
                row[-1].x1 = word["x1"]
            else:
                row.append(Segment(word["text"], word["x0"], word["x1"], word["top"], word["size"]))
        rows.append(row)
    return rows


def _clean(text: str) -> str:
    return re.sub(r"[\s:.]+$", "", text.strip().casefold())


class LayoutReader:
    def __init__(self, config: LayoutConfig) -> None:
        self.config = config
        self.labels = self._merge(LABELS, config.labels)
        self.columns = self._merge(COLUMNS, config.columns)
        self.warnings: list[str] = []

    @staticmethod
    def _merge(base: dict[str, list[str]], extra: dict[str, list[str]]) -> dict[str, list[str]]:
        unknown = set(extra) - set(base)
        if unknown:
            raise ExtractionError(f"layout settings: unknown fields {sorted(unknown)}")
        return {key: [x.casefold() for x in [*extra.get(key, []), *names]] for key, names in base.items()}

    def number(self, text: str) -> Decimal:
        return parse_decimal(text, self.config.decimal_separator)

    def _is_number(self, text: str) -> bool:
        return bool(
            re.fullmatch(
                r"[^\w]*(?:[A-Z]{3}\s*)?[^\w]*\d[\d.,\s]*\s*(?:%|[A-Z]{3}|[€£$])?\)?-?", text.strip()
            )
        )

    # --- line items ---

    def _header(self, row: Row) -> dict[str, Segment] | None:
        found: dict[str, Segment] = {}
        for segment in row:
            text = _clean(segment.text)
            for field, names in self.columns.items():
                if field not in found and text in names:
                    found[field] = segment
                    break
        needed = {"description", "quantity", "unit_price", "line_total"}
        return found if needed <= set(found) else None

    def _cells(self, row: Row, header: dict[str, Segment]) -> dict[str, str]:
        """Text columns line up on the left, number columns on the right: compare both edges."""
        cells: dict[str, str] = {}
        for segment in row:
            field = min(
                header, key=lambda f: min(abs(segment.x0 - header[f].x0), abs(segment.x1 - header[f].x1))
            )
            cells[field] = f"{cells[field]} {segment.text}" if field in cells else segment.text
        return cells

    def _line(self, cells: dict[str, str], number: int) -> InvoiceLine | None:
        needed = ("quantity", "unit_price", "line_total")
        if not all(f in cells and re.search(r"\d", cells[f]) for f in needed):
            return None
        quantity, unit = cells["quantity"], cells.get("unit")
        with_unit = re.fullmatch(r"([\d.,]+)\s+([A-Za-z]+)", quantity.strip())
        if with_unit:
            quantity, unit = with_unit.group(1), unit or with_unit.group(2)
        try:
            return InvoiceLine(
                line_no=number,
                description=cells.get("description", ""),
                sku=cells.get("sku"),
                quantity=self.number(quantity),
                unit=unit,
                unit_price=self.number(cells["unit_price"]),
                line_total=self.number(cells["line_total"]),
                tax_rate=self.number(cells["tax_rate"])
                if re.search(r"\d", cells.get("tax_rate", ""))
                else None,
            )
        except ValueError:
            self.warnings.append(f"Could not read a table row: {' | '.join(cells.values())}")
            return None

    def _items(self, pages: list[list[Row]]) -> tuple[list[InvoiceLine], list[Row]]:
        items: list[InvoiceLine] = []
        rest: list[Row] = []
        header: dict[str, Segment] | None = None
        for rows in pages:
            in_table, last = False, 0.0
            for row in rows:
                new_header = self._header(row)
                if new_header:
                    header, in_table, last = new_header, True, row[0].top
                    continue
                if not in_table or header is None:
                    rest.append(row)
                    continue
                cells = self._cells(row, header)
                near = row[0].top - last <= 2 * row[0].size  # a page footer is not part of the last description
                line = self._line(cells, len(items) + 1)
                if line:
                    items.append(line)
                    last = row[0].top
                elif near and set(cells) == {"description"} and items and not self._any_label(row[0].text):
                    items[-1].description += " " + cells["description"]  # wrapped description
                    last = row[0].top
                else:
                    in_table = False
                    rest.append(row)
        return items, rest

    # --- labelled values ---

    def _split_label(self, text: str, names: list[str]) -> str | None:
        """The text after the label, '' if the segment is only the label, None if it is not the label."""
        folded = text.strip().casefold()
        for name in sorted(names, key=len, reverse=True):
            if folded.startswith(name):
                remainder = text.strip()[len(name) :]
                if not remainder or not remainder[0].isalnum():
                    return remainder.lstrip(" :.#").strip()
        return None

    def _any_label(self, text: str) -> bool:
        return any(
            self._split_label(text, names) is not None for names in [*self.labels.values(), CHARGE_LABELS]
        )

    def _value(self, rows: list[Row], field: str) -> str | None:
        candidates = []
        for index, row in enumerate(rows):
            for position, segment in enumerate(row):
                names = [n for n in self.labels[field]]
                remainder = self._split_label(segment.text, names)
                if remainder is None:
                    continue
                longest = max(len(n) for n in names if segment.text.strip().casefold().startswith(n))
                other = max(
                    (len(n) for key, ns in self.labels.items() if key != field for n in ns
                     if self._split_label(segment.text, [n]) is not None),
                    default=0,
                )  # fmt: skip
                if other > longest:
                    continue  # "Invoice date" must not be read as "Invoice"
                if field in AMOUNTS:
                    numbers = [s.text for s in row[position:] if self._is_number(s.text)]
                    trailing = re.search(r"(?:[A-Z]{3}|[€£$])\s*[\d.,]+$|(?<!\S)[\d.,]+$", remainder)
                    value = numbers[-1] if numbers else trailing.group() if trailing else None
                elif remainder:
                    value = remainder
                elif position + 1 < len(row) and not self._any_label(row[position + 1].text):
                    value = row[position + 1].text
                else:
                    value = self._below(rows, index, segment)
                if value:
                    candidates.append((-longest, index, value))
        return min(candidates)[2] if candidates else None

    def _below(self, rows: list[Row], index: int, label: Segment) -> str | None:
        for row in rows[index + 1 : index + 2]:
            near = [s for s in row if abs(s.x0 - label.x0) <= 4]
            if near and not self._any_label(near[0].text):
                return near[0].text
        return None

    def _charges(self, rows: list[Row]) -> list[Charge]:
        charges = []
        for row in rows:
            if (
                self._split_label(row[0].text, CHARGE_LABELS) is None
                or len(row) < 2
                or not self._is_number(row[-1].text)
            ):
                continue
            amount = self.number(row[-1].text)
            if "discount" in row[0].text.casefold():
                amount = -abs(amount)
            charges.append(Charge(description=row[0].text.rstrip(": "), amount=amount))
        return charges

    def read(self, data: bytes) -> ExtractedDocument:
        try:
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                pages = [_rows(page) for page in pdf.pages]
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        except Exception as exc:  # pdfplumber raises many unrelated types on damaged files
            raise ExtractionError(f"The PDF could not be opened: {exc}") from exc
        if not text.strip():
            raise ExtractionError("The PDF is a scan without text. Reading scans needs the LLM.")
        items, rest = self._items(pages)
        values = {field: self._value(rest, field) for field in self.labels}
        fields: dict[str, Any] = {
            k: values[k]
            for k in ("invoice_number", "vendor_tax_id", "vendor_iban", "referenced_invoice", "buyer_name")
        }
        for name in DATES:
            fields[name] = self._parsed(name, values[name], lambda v: parse_date(v, self.config.date_format))
        for name in AMOUNTS:
            fields[name] = self._parsed(name, values[name], self.number)
        terms = re.search(r"\d+", values["payment_terms"] or "")
        orders = re.split(r"[,;]\s*|\s+and\s+", values["po_numbers"] or "")
        title = " ".join(s.text for row in pages[0][:8] for s in row).casefold()
        invoice = Invoice(
            **fields,
            doc_type="credit_note" if "credit note" in title or "credit memo" in title else "invoice",
            payment_terms_days=int(terms.group()) if terms else None,
            vendor_name=values["vendor_name"] or self._largest(pages[0]),
            po_numbers=[o.strip() for o in orders if o.strip()],
            currency=self._currency(values, text),
            lines=items,
            charges=self._charges(rest),
        )
        return ExtractedDocument(invoice=invoice, method="layout", raw_text=text, warnings=self.warnings)

    def _parsed(self, name: str, value: str | None, parse: Any) -> Any:
        if value is None:
            return None
        try:
            return parse(value)
        except ValueError as exc:
            self.warnings.append(f"{name.replace('_', ' ').capitalize()}: {exc}.")
            return None

    @staticmethod
    def _largest(rows: list[Row]) -> str | None:
        """Letterhead: the biggest text at the top that is not the document title."""
        titles = {"invoice", "tax invoice", "credit note", "credit memo"}
        options = [s for row in rows[:8] for s in row if _clean(s.text) not in titles]
        return max(options, key=lambda s: (s.size, -s.top)).text if options else None

    @staticmethod
    def _currency(values: dict[str, str | None], text: str) -> str | None:
        for candidate in (values["currency"], *(values[a] for a in ("gross_total", "net_total"))):
            found = re.search(r"\b[A-Z]{3}\b|[€£$]", candidate or "")
            if found and currency_code(found.group()):
                return currency_code(found.group())
        symbols = {currency_code(s) for s in re.findall(r"[€£$]", text)}
        return symbols.pop() if len(symbols) == 1 else None


def read_pdf_layout(data: bytes, config: LayoutConfig) -> ExtractedDocument:
    return LayoutReader(config).read(data)
