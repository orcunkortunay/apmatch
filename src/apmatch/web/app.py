"""Web screen and JSON API.

There is no login yet, so the server only answers on this computer. Put it behind your single sign-on before
anyone else can reach it (see docs/ADAPTING.md).
"""

from __future__ import annotations

import csv
import io
import threading
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from urllib.parse import quote, urlparse

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ..config import CompanyProfile, ConfigError, list_companies, load_profile
from ..connectors import DataError
from ..llm import LLM, LLMError
from ..models import Invoice, Outcome, Severity
from ..normalize import fmt, fmt_qty, role_name
from ..pipeline import Pipeline
from ..store import UNDECIDED, Item, NotAllowed, Store, or_higher, required_role

MAX_BYTES = 15 * 1024 * 1024
HERE = Path(__file__).parent


def create_app(companies: Path, data: Path, use_llm: bool = True, hosts: list[str] | None = None) -> FastAPI:
    app = FastAPI(title="apmatch", version="0.1.0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts or ["localhost", "127.0.0.1", "testserver"])
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    templates.env.filters |= {
        "money": fmt,
        "signed": _signed_total,
        "qty": fmt_qty,
        "words": lambda s: s.replace("_", " "),
        "role": role_name,
        "day": lambda d: f"{d.day} {d:%b %Y}",
    }
    store = Store(data)
    locks: dict[str, threading.Lock] = defaultdict(threading.Lock)

    @app.middleware("http")
    async def same_origin(request: Request, call_next):  # noqa: ANN001, ANN202
        """Another website open in the same browser must not be able to post here."""
        origin = request.headers.get("origin")
        if (
            request.method not in ("GET", "HEAD")
            and origin
            and urlparse(origin).netloc != request.headers.get("host")
        ):
            return JSONResponse({"detail": "Cross-site request refused."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def profile_of(company: str) -> CompanyProfile:
        if company not in list_companies(companies):
            raise HTTPException(404, "Unknown company")
        try:
            return load_profile(companies / company)
        except ConfigError as exc:
            raise HTTPException(500, str(exc)) from exc

    def item_of(company: str, item_id: int) -> Item:
        item = store.get(company, item_id)
        if item is None:
            raise HTTPException(404, "Invoice not found")
        return item

    def process(company: str, filename: str, content: bytes) -> tuple[Item, bool]:
        """Returns the queue entry, and whether it is new."""
        profile = profile_of(company)
        if not content:
            raise HTTPException(400, "The file is empty.")
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "The file is larger than 15 MB.")
        with locks[company]:  # one at a time, so that two copies cannot pass the duplicate check together
            known = store.find(company, content)
            if known:
                return known, False
            try:
                # Built anew each time, so that current ERP data and settings are used.
                pipeline = Pipeline(profile, LLM.available(profile.llm) if use_llm else None)
                result = pipeline.process(content, filename, lambda vendor: store.queued(company, vendor))
            except (ConfigError, DataError, LLMError) as exc:
                raise HTTPException(500, str(exc)) from exc
            return store.add(content, result), True

    def check_again(company: str, item_id: int) -> Item:
        """Compare with today's ERP data, e.g. after a missing goods receipt was booked. Reads no file again."""
        item, profile = item_of(company, item_id), profile_of(company)
        if item.status not in UNDECIDED:
            raise NotAllowed("Only invoices that are still open can be checked again.")
        with locks[company]:
            try:
                pipeline = Pipeline(profile, LLM.available(profile.llm) if use_llm else None)
                result = pipeline.process(
                    store.content(item),
                    item.filename,
                    lambda vendor: store.queued(company, vendor, before=item.id),
                    item.result.document,
                )
            except (ConfigError, DataError, LLMError) as exc:
                raise HTTPException(500, str(exc)) from exc
            return store.update_result(item, result)

    def page(
        request: Request, name: str, company: str, status_code: int = 200, **context: object
    ) -> HTMLResponse:
        profile = profile_of(company)
        names = []
        for key in list_companies(companies):
            try:
                names.append((key, load_profile(companies / key).company.name))
            except ConfigError:
                names.append((key, f"{key} (settings have errors)"))
        base = {
            "profile": profile,
            "company": company,
            "companies": names,
            "Outcome": Outcome,
            "Severity": Severity,
        }
        return templates.TemplateResponse(request, name, {**base, **context}, status_code=status_code)

    # --- pages ---

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        known = list_companies(companies)
        if not known:
            raise HTTPException(404, f"No company found in {companies}")
        return RedirectResponse(f"/c/{known[0]}")

    @app.get("/c/{company}", response_class=HTMLResponse, include_in_schema=False)
    def queue(request: Request, company: str, show: str = "open", message: str = "") -> HTMLResponse:
        items = store.list(company)
        order = {Outcome.REJECT: 0, Outcome.REVIEW: 1, Outcome.APPROVE: 2}
        waiting = sorted(
            (i for i in items if i.status in UNDECIDED),
            key=lambda i: (order[i.result.decision.outcome], i.result.payment_due or date.max),
        )
        done = [i for i in items if i.status not in UNDECIDED]
        holds = {i.id: store.waiting_for(i.id) for i in waiting if i.status == "on_hold"}
        counts = {o.value: sum(i.result.decision.outcome is o for i in waiting) for o in Outcome}
        return page(
            request, "queue.html", company, items=done if show == "done" else waiting, show=show, counts=counts,
            waiting=len(waiting), done=len(done), message=message, holds=holds,
            exported=store.exported(company), today=date.today(),
        )  # fmt: skip

    @app.post("/c/{company}/upload", include_in_schema=False)
    def upload_form(company: str, files: Annotated[list[UploadFile], File()]) -> RedirectResponse:
        results = [process(company, f.filename or "invoice", f.file.read(MAX_BYTES + 1)) for f in files]
        if len(results) == 1:
            item, new = results[0]
            return RedirectResponse(f"/c/{company}/invoices/{item.id}{'' if new else '?known=1'}", 303)
        added = sum(new for _, new in results)
        text = f"{added} added." + (
            f" {len(results) - added} were already here." if added < len(results) else ""
        )
        return RedirectResponse(f"/c/{company}?message={quote(text)}", 303)

    def detail(
        request: Request,
        company: str,
        item_id: int,
        error: str = "",
        form: dict | None = None,
        known: bool = False,
    ) -> HTMLResponse:
        item = item_of(company, item_id)
        invoice = item.result.document.invoice if item.result.document else None
        lines = list(zip(invoice.lines, item.result.matches, strict=True)) if invoice else []
        needed = required_role(profile_of(company), item.result)
        flagged = {f.line_no for f in item.result.findings if f.line_no and f.severity is not Severity.INFO}
        return page(
            request, "detail.html", company, 400 if error else 200, item=item, r=item.result, invoice=invoice,
            lines=lines, flagged=flagged, events=store.events(item_id), error=error, form=form or {}, known=known,
            needed=needed, approver=or_higher(profile_of(company), needed), waiting_for=store.waiting_for(item_id),
            exported=store.exported(company).get(item_id),
        )  # fmt: skip

    @app.get("/c/{company}/invoices/{item_id}", response_class=HTMLResponse, include_in_schema=False)
    def show_invoice(request: Request, company: str, item_id: int, known: bool = False) -> HTMLResponse:
        return detail(request, company, item_id, known=known)

    @app.post("/c/{company}/invoices/{item_id}", include_in_schema=False, response_model=None)
    def decide_form(
        request: Request, company: str, item_id: int, action: Annotated[str, Form()], actor: Annotated[str, Form()] = "",
        role: Annotated[str, Form()] = "", comment: Annotated[str, Form()] = "",
    ) -> Response:  # fmt: skip
        try:
            store.decide(profile_of(company), item_id, action, actor, role, comment)
        except NotAllowed as exc:
            return detail(
                request, company, item_id, str(exc), {"actor": actor, "role": role, "comment": comment}
            )
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.post("/c/{company}/invoices/{item_id}/check", include_in_schema=False, response_model=None)
    def check_form(request: Request, company: str, item_id: int) -> Response:
        try:
            check_again(company, item_id)
        except NotAllowed as exc:
            return detail(request, company, item_id, str(exc))
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.get("/c/{company}/invoices/{item_id}/file", include_in_schema=False)
    def original(company: str, item_id: int) -> Response:
        item = item_of(company, item_id)
        content = store.content(item)
        is_pdf = content.lstrip()[:4] == b"%PDF"
        disposition = "inline" if is_pdf else "attachment"
        return Response(
            content,
            media_type="application/pdf" if is_pdf else "text/plain; charset=utf-8",
            headers={
                "Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(item.filename, safe='')}"
            },
        )

    @app.get("/c/{company}/rules", response_class=HTMLResponse, include_in_schema=False)
    def rules(request: Request, company: str) -> HTMLResponse:
        pipeline = Pipeline(profile_of(company))
        return page(
            request, "rules.html", company, catalogue=pipeline.catalogue, policies=pipeline.policies.sections
        )

    # --- API ---

    @app.get("/api/companies")
    def api_companies() -> list[str]:
        return list_companies(companies)

    @app.post("/api/{company}/invoices", status_code=201)
    def api_process(company: str, file: Annotated[UploadFile, File()], response: Response) -> Item:
        """Process one PDF or UBL file. Returns 200 with the earlier result if the same file is known."""
        item, new = process(company, file.filename or "invoice", file.file.read(MAX_BYTES + 1))
        if not new:
            response.status_code = 200
        return item

    @app.get("/api/{company}/invoices")
    def api_list(company: str, status: str | None = None) -> list[Item]:
        profile_of(company)
        return [i for i in store.list(company) if status in (None, i.status)]

    @app.get("/api/{company}/invoices/{item_id}")
    def api_get(company: str, item_id: int) -> Item:
        return item_of(company, item_id)

    @app.post("/api/{company}/invoices/{item_id}/decision")
    def api_decide(
        company: str, item_id: int, action: Annotated[str, Form()], actor: Annotated[str, Form()],
        role: Annotated[str, Form()], comment: Annotated[str, Form()] = "",
    ) -> Item:  # fmt: skip
        item_of(company, item_id)
        try:
            return store.decide(profile_of(company), item_id, action, actor, role, comment)
        except NotAllowed as exc:
            raise HTTPException(403, str(exc)) from exc

    @app.post("/api/{company}/invoices/{item_id}/check")
    def api_check(company: str, item_id: int) -> Item:
        """Check an open invoice again with current ERP data."""
        try:
            return check_again(company, item_id)
        except NotAllowed as exc:
            raise HTTPException(403, str(exc)) from exc

    @app.post("/api/{company}/export")
    def api_export(company: str) -> Response:
        """Approved documents that were not exported before. Each one is handed out once, so that none is posted twice."""
        profile_of(company)
        return _csv(store.export(company), store.exported(company), f"{company}-{date.today()}.csv")

    @app.post("/c/{company}/export", include_in_schema=False)
    def export_button(company: str) -> Response:
        profile_of(company)
        if items := store.export(company):
            return _csv(items, store.exported(company), f"{company}-{date.today()}.csv")
        text = "Nothing new to export. Approved invoices are exported once."
        return RedirectResponse(f"/c/{company}?show=done&message={quote(text)}", 303)

    @app.get("/api/{company}/approved.csv")
    def api_approved(company: str) -> Response:
        """All approved documents with the time of their export, for example if a file was lost. Marks nothing."""
        profile_of(company)
        items = [i for i in reversed(store.list(company)) if i.status == "approved"]
        return _csv(items, store.exported(company), f"{company}-all-approved.csv")

    return app


def _csv(items: list[Item], exported: dict[int, str], filename: str) -> Response:
    """Amounts of credit notes are negative, so that they are deducted."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["document_type", "vendor_id", "vendor", "invoice_number", "credits_invoice", "invoice_date", "due_date",
         "due_date_on_invoice", "currency", "net", "tax", "gross", "orders", "cost_centers", "exported_at"]
    )  # fmt: skip
    for item in items:
        if item.result.document is None:
            continue
        inv = item.result.document.invoice
        credit = inv.doc_type == "credit_note"
        amounts = [_signed(inv, amount) for amount in (inv.net_total, inv.tax_total, inv.gross_total)]
        row = [inv.doc_type, item.result.vendor_id, item.result.vendor_name, inv.invoice_number,
               inv.referenced_invoice if credit else None, inv.invoice_date, item.result.payment_due, inv.due_date,
               inv.currency, *amounts, " ".join(inv.po_numbers), " ".join(item.result.cost_centers),
               exported.get(item.id)]  # fmt: skip
        writer.writerow([_safe_cell(value) for value in row])
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _signed(inv: Invoice, amount: Decimal | None) -> Decimal | None:
    """Money we get back is negative."""
    return -abs(amount) if amount is not None and inv.doc_type == "credit_note" else amount


def _signed_total(inv: Invoice) -> str:
    return fmt(_signed(inv, inv.gross_total))


def _safe_cell(value: object) -> object:
    """Text from an invoice must not become a formula when the file is opened in Excel."""
    return f"'{value}" if isinstance(value, str) and value[:1] in "=+-@\t\r" and value else value
