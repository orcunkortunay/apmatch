"""What a person changes when an invoice was misread or something is missing on it.

The bank account cannot be changed here: that would be a way around the most important check. If it was misread, a person
can still approve the invoice and say why.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Any

from .models import Charge, Correction, ExtractedDocument, Invoice, InvoiceLine
from .normalize import compact

FIELDS = {
    "vendor_name": "vendor", "vendor_tax_id": "tax ID", "buyer_name": "addressed to", "invoice_number": "invoice number",
    "invoice_date": "invoice date", "due_date": "due date", "po_numbers": "order", "referenced_invoice": "credited invoice",
    "currency": "currency", "net_total": "net total", "tax_total": "tax", "gross_total": "gross total",
}  # fmt: skip
LINE = {
    "description": "description", "sku": "item number", "quantity": "quantity", "unit": "unit", "unit_price": "price",
    "tax_rate": "VAT rate", "line_total": "total",
}  # fmt: skip
CHARGE = {"description": "description", "amount": "amount"}
DATES, MONEY = {"invoice_date", "due_date"}, {"net_total", "tax_total", "gross_total", "unit_price", "line_total", "amount"}
NUMBERS = MONEY | {"quantity", "tax_rate"}
NEEDED = {"description", "quantity", "unit_price", "line_total", "amount"}


class CorrectionError(ValueError):
    """A value that cannot be used. The text is shown to the person who entered it."""


def order_numbers(invoice: Invoice) -> list[str]:
    """Some invoices name the order in the head, some on every line."""
    numbers = [*invoice.po_numbers, *(line.po_number for line in invoice.lines if line.po_number)]
    return list({compact(n): n for n in reversed(numbers)}.values())[::-1]


def _text(name: str, value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, Decimal):
        return " ".join(str(value).split())  # a form field has no line breaks
    value = value.normalize()
    return f"{value.quantize(Decimal('0.01')) if name in MONEY and value.as_tuple().exponent > -2 else value:f}"


def _parts(model: InvoiceLine | Charge, names: dict[str, str]) -> dict[str, str]:
    return {name: _text(name, getattr(model, name)) for name in names}


def values_of(invoice: Invoice | None) -> dict[str, str]:
    """Everything that can be corrected, as text for a form. Lines are called line.1.quantity, charges charge.1.amount."""
    invoice = invoice or Invoice()
    values = {name: _text(name, getattr(invoice, name)) for name in FIELDS if name != "po_numbers"}
    values["po_numbers"] = ", ".join(order_numbers(invoice))
    for line in invoice.lines:
        values |= {f"line.{line.line_no}.{name}": text for name, text in _parts(line, LINE).items()}
    for number, charge in enumerate(invoice.charges, 1):
        values |= {f"charge.{number}.{name}": text for name, text in _parts(charge, CHARGE).items()}
    return values


def _parse(name: str, text: str, label: str) -> Any:
    if not text:
        return None
    if len(text) > 300:
        raise CorrectionError(f"{label}: the text is too long.")
    if not text.isprintable():
        raise CorrectionError(f"{label}: the text has characters that cannot be used.")
    if name in NUMBERS:  # no guessing what 1,234 means
        if not re.fullmatch(r"-?[0-9]{1,12}(\.[0-9]{1,6})?", text):
            raise CorrectionError(f"{label}: write numbers like 1234.50, without a comma.")
        return Decimal(text)
    if name in DATES:
        if not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
            raise CorrectionError(f"{label}: write dates like 2026-12-31.")
        try:
            return date.fromisoformat(text)
        except ValueError:
            raise CorrectionError(f"{label}: this day does not exist.") from None
    if name == "currency":
        if not re.fullmatch(r"[A-Za-z]{3}", text):
            raise CorrectionError(f"{label}: use three letters, such as EUR.")
        return text.upper()
    return text


def _row(kind: str, number: int | str, names: dict[str, str], old: dict[str, str], given: dict[str, str]) -> dict[str, Any] | None:
    """The new values of one line or charge, or None if every field is empty. What stays the same is not read again: an
    e-invoice may have prices with more digits than a person can enter."""
    texts = {name: given.get(f"{kind}.{number}.{name}", old.get(name, "")) for name in names}
    if not any(texts.values()):
        return None
    where = f"New {kind}" if number == "new" else f"{kind.capitalize()} {number}"
    changed = [name for name in names if not old or texts[name] != old[name]]
    if empty := [names[name] for name in changed if name in NEEDED and not texts[name]]:
        raise CorrectionError(f"{where}: {' and '.join(empty)} missing. To remove it, empty every field.")
    return {name: _parse(name, texts[name], f"{where}, {names[name]}") for name in changed}


def _check_names(invoice: Invoice, given: dict[str, str]) -> None:
    known = set(FIELDS)
    known |= {f"line.{n}.{name}" for n in [*(x.line_no for x in invoice.lines), "new"] for name in LINE}
    known |= {f"charge.{n}.{name}" for n in [*range(1, len(invoice.charges) + 1), "new"] for name in CHARGE}
    if unknown := sorted(set(given) - known):
        raise CorrectionError(f"This cannot be corrected: {', '.join(unknown)}.")


def _check_sign(old: Invoice, new: Invoice) -> None:
    """A negative total makes a credit note, so a wrong sign would turn a payment into a deduction."""
    before, after = old.gross_total or 0, new.gross_total or 0
    if after < 0 <= before and new.doc_type == "invoice" or before < 0 <= after:
        raise CorrectionError(
            "Gross total: the sign cannot be changed, because only a credit note is negative. Reject the invoice and enter it in the ERP."
        )


def apply(document: ExtractedDocument | None, given: dict[str, str | None], by: str) -> tuple[ExtractedDocument, list[Correction]]:
    """A corrected copy, and what is different. Fields that are not given stay as they are."""
    if document is None:  # the file could not be read, so a person types it in
        document = ExtractedDocument(invoice=Invoice(), method="manual")
    texts = {name: " ".join((text or "").split()) for name, text in given.items()}
    old, new = document.invoice, document.model_copy(deep=True)
    _check_names(old, texts)
    for name, label in FIELDS.items():
        if name in texts and name != "po_numbers" and texts[name] != _text(name, getattr(old, name)):
            setattr(new.invoice, name, _parse(name, texts[name], label.capitalize()))
    _check_sign(old, new.invoice)
    new.invoice.lines, new.invoice.charges = [], []
    for line in [*old.lines, None]:
        row = _row("line", line.line_no if line else "new", LINE, _parts(line, LINE) if line else {}, texts)
        if row is not None:
            number = line.line_no if line else max((x.line_no for x in old.lines), default=0) + 1
            new.invoice.lines.append((line or InvoiceLine.model_construct(line_no=number)).model_copy(update=row))
    for number, charge in [*enumerate(old.charges, 1), ("new", None)]:
        row = _row("charge", number, CHARGE, _parts(charge, CHARGE) if charge else {}, texts)
        if row is not None:
            new.invoice.charges.append((charge or Charge.model_construct()).model_copy(update=row))
    if "po_numbers" in texts:
        wanted = [n.strip() for n in re.split(r"[,;]", texts["po_numbers"]) if n.strip()]
        if [compact(n) for n in wanted] != [compact(n) for n in order_numbers(old)]:
            new.invoice.po_numbers = wanted
            for line in new.invoice.lines:  # the old number may also stand on the lines
                if line.po_number and compact(line.po_number) not in {compact(n) for n in wanted}:
                    line.po_number = line.po_line = None
    new.invoice = Invoice.model_validate(new.invoice.model_dump())
    changes = _differences(old, new.invoice, by)
    new.as_read = document.as_read or old
    earlier = {(c.field, c.after): c.by for c in document.corrections}
    new.corrections = _differences(new.as_read, new.invoice, by)
    for change in new.corrections:
        change.by = earlier.get((change.field, change.after), by)
    if not new.corrections:
        new.invoice, new.as_read = new.as_read.model_copy(deep=True), None
    return new, changes


def _differences(old: Invoice, new: Invoice, by: str) -> list[Correction]:
    before, after = values_of(old), values_of(new)
    changes = [
        Correction(field=name, label=label, before=before[name] or None, after=after[name] or None, by=by)
        for name, label in FIELDS.items()
        if before[name] != after[name]
    ]
    lines = {x.line_no: x for x in old.lines}, {x.line_no: x for x in new.lines}
    for number in sorted(set(lines[0]) | set(lines[1])):
        was, now = (side.get(number) for side in lines)
        if was is None or now is None:
            changes.append(Correction(field=f"line.{number}", label=f"line {number}", before=_short(was), after=_short(now), by=by))
            continue
        a, b = _parts(was, LINE), _parts(now, LINE)
        changes += [
            Correction(field=f"line.{number}.{n}", label=f"line {number} {label}", before=a[n] or None, after=b[n] or None, by=by)
            for n, label in LINE.items()
            if a[n] != b[n]
        ]
    charges = [", ".join(f"{c.description} {_text('amount', c.amount)}" for c in x.charges) or None for x in (old, new)]
    if charges[0] != charges[1]:
        changes.append(Correction(field="charges", label="charges", before=charges[0], after=charges[1], by=by))
    return changes


def _short(line: InvoiceLine | None) -> str | None:
    if line is None:
        return None
    text = _parts(line, LINE)
    more = [f"{LINE[name]} {text[name]}" for name in ("sku", "unit", "tax_rate") if text[name]]
    return ", ".join([f"{text['description']}, {text['quantity']} x {text['unit_price']} = {text['line_total']}", *more])
