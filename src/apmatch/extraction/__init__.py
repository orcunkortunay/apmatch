"""Read an uploaded file into an `ExtractedDocument`.

Order of preference: e-invoice data (exact, no model) > LLM > offline layout reader.
"""

from __future__ import annotations

from ..config import CompanyProfile
from ..llm import LLM, LLMError
from ..models import ExtractedDocument
from .errors import ExtractionError
from .hybrid import read_hybrid
from .layout import read_pdf_layout
from .xml import read_xml


def extract(data: bytes, filename: str, profile: CompanyProfile, llm: LLM | None) -> ExtractedDocument:
    head = data.lstrip(b"\xef\xbb\xbf \r\n\t")[:5]
    if head.startswith(b"<"):
        return read_xml(data)
    if not head.startswith(b"%PDF"):
        raise ExtractionError(f"{filename} is neither a PDF nor an XML e-invoice.")
    document, note = read_hybrid(data)
    if document is None:
        document = _read_page(data, profile, llm)
        document.remarks += [note] if note else []
    return document


def _read_page(data: bytes, profile: CompanyProfile, llm: LLM | None) -> ExtractedDocument:
    if llm is None:
        return read_pdf_layout(data, profile.layout)
    from .llm import read_pdf_llm

    try:
        return read_pdf_llm(data, llm, profile)
    except LLMError as exc:
        if profile.llm.mode == "required":
            raise ExtractionError(f"The model could not read the document: {exc}") from exc
        document = read_pdf_layout(data, profile.layout)
        document.warnings.append(f"The model was unavailable ({exc}), so the offline reader was used.")
        return document


__all__ = ["ExtractionError", "extract"]
