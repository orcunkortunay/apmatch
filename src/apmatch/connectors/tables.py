"""CSV and SQL connectors. Both read rows, then share one mapping step onto the domain model."""

from __future__ import annotations

import csv
import re
import sqlite3
from collections import defaultdict
from collections.abc import Callable
from decimal import Decimal
from functools import cached_property
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ..config import CompanyProfile, TableConfig
from ..models import POLine, PostedInvoice, PurchaseOrder, Receipt, Vendor
from ..normalize import compact, parse_date, parse_decimal
from .base import Connector, DataError

DECIMALS = {"quantity", "unit_price", "gross_total", "line_total"}
DATES = {"order_date", "received_on", "invoice_date"}
INTEGERS = {"line_no", "po_line", "payment_terms_days"}
LISTS = {"aliases", "ibans"}
BOOLEANS = {"receipt_required"}

# field -> required. A customer's table must provide the required ones (by column or default).
SCHEMA: dict[str, dict[str, bool]] = {
    "vendors": {
        "vendor_id": True,
        "name": True,
        "aliases": False,
        "tax_id": False,
        "ibans": False,
        "status": False,
        "category": False,
        "payment_terms_days": False,
        "email": False,
    },
    "orders": {
        "po_number": True,
        "vendor_id": True,
        "currency": True,
        "status": False,
        "order_date": False,
        "requester": False,
        "cost_center": False,
    },
    "order_lines": {
        "po_number": True,
        "line_no": True,
        "description": True,
        "sku": False,
        "vendor_sku": False,
        "quantity": True,
        "unit": False,
        "unit_price": True,
        "receipt_required": False,
    },
    "receipts": {
        "receipt_no": True,
        "po_number": True,
        "po_line": True,
        "quantity": True,
        "received_on": False,
    },
    "posted_invoices": {
        "vendor_id": True,
        "doc_type": False,
        "invoice_number": True,
        "credits_invoice": False,
        "invoice_date": False,
        "gross_total": False,
        "currency": False,
        "po_number": False,
        "po_line": False,
        "quantity": False,
        "line_total": False,
        "account": False,
        "cost_center": False,
    },
}
OPTIONAL_TABLES = {"receipts", "posted_invoices"}


class TableConnector(Connector):
    def _rows(self, table: TableConfig) -> list[dict[str, Any]]:
        raise NotImplementedError

    def __init__(self, profile: CompanyProfile) -> None:
        super().__init__(profile)
        tables = profile.data.tables
        unknown = set(tables) - set(SCHEMA)
        missing = set(SCHEMA) - set(tables) - OPTIONAL_TABLES
        if unknown or missing:
            raise DataError(f"data.tables: unknown {sorted(unknown)}, missing {sorted(missing)}")
        if profile.matching.mode == "three_way" and "receipts" not in tables:
            raise DataError("three_way matching needs a 'receipts' table")
        for name, table in tables.items():
            bad = (set(table.columns) | set(table.values) | set(table.defaults)) - set(SCHEMA[name])
            if bad:
                raise DataError(f"data.tables.{name}: unknown fields {sorted(bad)}")

    @property
    def location(self) -> Path:
        return (self.profile.root / self.profile.data.location).resolve()

    def _convert(self, field: str, value: Any) -> Any:
        data = self.profile.data
        if field in DECIMALS:
            return parse_decimal(value, data.decimal_separator if isinstance(value, str) else None)
        if field in DATES:
            return parse_date(value, data.date_format if isinstance(value, str) else None)
        if field in INTEGERS:
            return int(str(value).strip())
        if field in LISTS:
            return [part.strip() for part in str(value).split(data.list_separator) if part.strip()]
        if field in BOOLEANS and not isinstance(value, bool):
            text = str(value).strip().lower()
            if text in {"1", "true", "yes", "y", "x"}:
                return True
            if text in {"0", "false", "no", "n"}:
                return False
            raise ValueError(f"not a yes/no value: {value!r}")
        return value.strip() if isinstance(value, str) else value if isinstance(value, bool) else str(value)

    def _load(self, name: str) -> list[dict[str, Any]]:
        table = self.profile.data.tables.get(name)
        if table is None:
            return []
        rows = self._rows(table)
        if rows:
            absent = [c for c in table.columns.values() if c not in rows[0]]
            if absent:
                raise DataError(f"{name}: column(s) {absent} not in {table.source}. Found: {list(rows[0])}")
        records = []
        for number, row in enumerate(rows, start=1):
            record: dict[str, Any] = {}
            for field, required in SCHEMA[name].items():
                raw = row.get(table.columns.get(field, field))
                if raw is None or (isinstance(raw, str) and not raw.strip()):
                    raw = table.defaults.get(field)
                elif field in table.values:
                    mapping = table.values[field]
                    key = str(raw).strip()
                    if key not in mapping:
                        raise DataError(f"{name} row {number}: no mapping for {field}={key!r}")
                    raw = mapping[key]
                if raw is None:
                    if required:
                        raise DataError(f"{name} row {number}: '{field}' is empty")
                    continue
                try:
                    record[field] = self._convert(field, raw)
                except ValueError as exc:
                    raise DataError(f"{name} row {number}, {field}: {exc}") from exc
            records.append(record)
        return records

    def _build(self, name: str, factory: Callable[..., Any], record: dict[str, Any]) -> Any:
        try:
            return factory(**record)
        except ValidationError as exc:
            first = exc.errors()[0]
            raise DataError(
                f"{name}: {'.'.join(map(str, first['loc']))}: {first['msg']} in {record}"
            ) from exc

    @cached_property
    def _vendors(self) -> list[Vendor]:
        return [self._build("vendors", Vendor, r) for r in self._load("vendors")]

    @cached_property
    def _orders(self) -> dict[str, PurchaseOrder]:
        orders: dict[str, PurchaseOrder] = {}
        for record in self._load("orders"):
            key = compact(record["po_number"])
            if key in orders:
                raise DataError(f"orders: duplicate PO number {record['po_number']}")
            orders[key] = self._build("orders", PurchaseOrder, record)
        for record in self._load("order_lines"):
            number = record.pop("po_number")
            order = orders.get(compact(number))
            if order is None:
                raise DataError(f"order_lines: PO {number} has lines but no header")
            order.lines.append(self._build("order_lines", POLine, record))
        return orders

    @cached_property
    def _receipts(self) -> dict[str, list[Receipt]]:
        grouped: dict[str, list[Receipt]] = defaultdict(list)
        for record in self._load("receipts"):
            grouped[compact(record["po_number"])].append(self._build("receipts", Receipt, record))
        return grouped

    @cached_property
    def _posted(self) -> dict[str, list[PostedInvoice]]:
        """Rows are one per invoice line. Header fields repeat and are taken from the first row.

        ERPs write credit notes with either sign, so the sign is set here."""
        invoices: dict[tuple[str, str, str | None], PostedInvoice] = {}
        for record in self._load("posted_invoices"):
            po_number, po_line = record.pop("po_number", None), record.pop("po_line", None)
            quantity, amount = record.pop("quantity", None), record.pop("line_total", None)
            if record.get("credits_invoice") or (record.get("gross_total") or 0) < 0:
                record["doc_type"] = "credit_note"
            if record.get("doc_type") == "credit_note":
                quantity = quantity and -abs(quantity)
                amount = amount and -abs(amount)
                if "gross_total" in record:
                    record["gross_total"] = abs(record["gross_total"])
            key = (record["vendor_id"], record["invoice_number"], record.get("doc_type"))
            invoice = invoices.get(key)
            if invoice is None:
                invoice = invoices[key] = self._build("posted_invoices", PostedInvoice, record)
            if po_number and po_line is not None:
                ref = po_line_key(po_number, po_line)
                for sums, value in ((invoice.quantities, quantity), (invoice.amounts, amount)):
                    if value is not None:
                        sums[ref] = sums.get(ref, Decimal(0)) + value
        grouped: dict[str, list[PostedInvoice]] = defaultdict(list)
        for invoice in invoices.values():
            grouped[invoice.vendor_id].append(invoice)
        return grouped

    def vendors(self) -> list[Vendor]:
        return self._vendors

    def purchase_order(self, po_number: str) -> PurchaseOrder | None:
        return self._orders.get(compact(po_number))

    def open_orders(self, vendor_id: str) -> list[PurchaseOrder]:
        return [o for o in self._orders.values() if o.vendor_id == vendor_id and o.status == "open"]

    def receipts(self, po_number: str) -> list[Receipt]:
        return self._receipts.get(compact(po_number), [])

    def posted_invoices(self, vendor_id: str) -> list[PostedInvoice]:
        return self._posted.get(vendor_id, [])


def po_line_key(po_number: str, line_no: int) -> str:
    return f"{compact(po_number)}|{line_no}"


class CsvConnector(TableConnector):
    def _rows(self, table: TableConfig) -> list[dict[str, Any]]:
        path = self.location / table.source
        if not path.is_file():
            raise DataError(f"file not found: {path}")
        with path.open(encoding=self.profile.data.encoding, newline="") as handle:
            return list(csv.DictReader(handle, delimiter=self.profile.data.delimiter))


class SqliteConnector(TableConnector):
    """Reads through SQL, so joins and odd schemas can be handled in the query itself.

    For another database, subclass this and override `_connect`.
    """

    def _connect(self) -> Any:
        if not self.location.is_file():
            raise DataError(f"database not found: {self.location}")
        return sqlite3.connect(f"{self.location.as_uri()}?mode=ro", uri=True)

    def _rows(self, table: TableConfig) -> list[dict[str, Any]]:
        source = table.source.strip()
        query = f'SELECT * FROM "{source}"' if re.fullmatch(r"\w+", source) else source
        if not re.match(r"(?i)(select|with)\b", query):
            raise DataError("only SELECT queries are allowed")
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(query)
            names = [column[0] for column in cursor.description]
            return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            raise DataError(f"query failed: {exc}") from exc
        finally:
            connection.close()
