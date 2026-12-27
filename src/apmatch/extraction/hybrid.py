"""ZUGFeRD and Factur-X: a PDF for people that carries the same invoice as data for programs.

The data is exact, so it is used. But a page and its data can say different things, by mistake or on purpose, and then the
person who approves the page would pay something else. So the page text is kept, and the checks compare the two.
"""

from __future__ import annotations

import io

import pdfplumber
import pypdfium2

from ..models import ExtractedDocument
from .errors import ExtractionError
from .xml import read_xml

NAMES = {"factur-x.xml", "zugferd-invoice.xml", "xrechnung.xml"}


def page_text(data: bytes) -> str:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _attached(data: bytes) -> bytes | None:
    pdf = pypdfium2.PdfDocument(data)
    try:
        for index in range(pdf.count_attachments()):
            attachment = pdf.get_attachment(index)
            if attachment.get_name().lower() in NAMES:
                return bytes(attachment.get_data())
    finally:
        pdf.close()
    return None


def read_hybrid(data: bytes) -> tuple[ExtractedDocument | None, str]:
    """The document, or None if the PDF has to be read like any other. The text says why."""
    try:
        attached = _attached(data)
    except pypdfium2.PdfiumError:
        return None, ""  # the normal reader reports damaged files
    if attached is None:
        return None, ""
    try:
        document = read_xml(attached)
    except ExtractionError as exc:
        return None, f"The PDF contains e-invoice data that could not be used: {exc}"
    if not document.invoice.lines:
        return None, "The e-invoice data in this PDF has totals but no lines, so the page was read instead."
    try:
        document.page_text = page_text(data)
    except Exception:  # without the page there is nothing to compare with, which the checks report
        document.page_text = ""
    document.raw_text = f"{document.page_text}\n{document.raw_text}"
    document.method = "hybrid"
    return document, ""
