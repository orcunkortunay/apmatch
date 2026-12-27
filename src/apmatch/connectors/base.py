"""The only interface between the matching logic and a customer's ERP. It is read-only."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..config import CompanyProfile
from ..models import PostedInvoice, PurchaseOrder, Receipt, Vendor


class DataError(Exception):
    """Master data is missing or malformed."""


class Connector(ABC):
    def __init__(self, profile: CompanyProfile) -> None:
        self.profile = profile

    @abstractmethod
    def vendors(self) -> list[Vendor]: ...

    @abstractmethod
    def purchase_order(self, po_number: str) -> PurchaseOrder | None:
        """Look up by PO number, ignoring case, spaces and punctuation."""

    @abstractmethod
    def open_orders(self, vendor_id: str) -> list[PurchaseOrder]: ...

    @abstractmethod
    def receipts(self, po_number: str) -> list[Receipt]: ...

    @abstractmethod
    def posted_invoices(self, vendor_id: str) -> list[PostedInvoice]: ...
