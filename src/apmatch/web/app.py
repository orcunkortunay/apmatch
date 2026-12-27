"""Web screen and JSON API.

As soon as a user is entered ('apmatch user add'), everyone has to sign in, and names and roles come from the login.
Without users, the server only answers on this computer (see docs/SERVER.md).
"""

from __future__ import annotations

import csv
import io
import logging
import re
import threading
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from urllib.parse import quote, urlparse

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi import Path as InPath
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .. import __version__, corrections
from ..config import CompanyProfile, ConfigError, list_companies, load_profile
from ..connectors import DataError
from ..corrections import CorrectionError
from ..figures import figures
from ..llm import LLM, LLMError
from ..models import ExtractedDocument, Invoice, Outcome, Result, Severity
from ..normalize import compact, fmt, fmt_qty, role_name
from ..pipeline import Pipeline
from ..store import UNDECIDED, Item, NotAllowed, Outdated, Store, check_authority, or_higher, required_role
from ..users import SESSION_HOURS, VIEWER, TooManyTries, User, Users

MAX_BYTES = 15 * 1024 * 1024
HERE = Path(__file__).parent
COOKIE = "apmatch_session"
LOCAL_HOSTS = ["localhost", "127.0.0.1"]
LAST_DECIDED = 200  # older ones are found by searching
WRONG_COLUMN = {"line.price": "price", "line.over_ordered": "ordered", "line.not_received": "received"}


log = logging.getLogger(__name__)
ItemId = Annotated[int, InPath(ge=1, lt=2**63)]  # what the database can hold


class SignInFirst(Exception):
    pass


class CorrectionInput(BaseModel):
    """`values`: for example {"po_numbers": "4500000023", "line.1.quantity": "3"}. An empty text removes the value.
    `actor` is only used if there is no login. `seen` is the last event that was looked at."""

    values: dict[str, str | None]
    actor: str = ""
    seen: int | None = None


async def _form(request: Request) -> dict[str, str]:
    """Every field of a form. An invoice with 150 lines has more than the 1,000 that are allowed otherwise."""
    return {name: value for name, value in (await request.form(max_fields=20_000)).items() if isinstance(value, str)}


def create_app(
    companies: Path, data: Path, use_llm: bool = True, hosts: list[str] | None = None, login: bool = False
) -> FastAPI:
    """`hosts`: names under which other computers reach the server. `login`: required even if there are no users."""
    users = Users(data)

    def guard(request: Request) -> None:
        """Runs before every page and API call. `request.state.user` stays None only if there is no login at all."""
        request.state.user = None
        if request.url.path == "/login" or not (login or users.exist()):
            return
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        secret = token.strip() if scheme.lower() == "bearer" else request.cookies.get(COOKIE)
        user = users.by_secret(secret) if secret else None
        if user is None:
            raise SignInFirst
        company = request.path_params.get("company")
        if company is not None and company not in user.roles:
            raise HTTPException(404, "Unknown company")
        if company is not None and user.roles[company] == VIEWER and request.method not in ("GET", "HEAD"):
            raise HTTPException(403, "Your role may only look.")
        request.state.user = user

    app = FastAPI(title="apmatch", version=__version__, dependencies=[Depends(guard)], docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[*LOCAL_HOSTS, *(hosts or [])])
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
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'self'; base-uri 'none'; form-action 'self'"
        if not request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"  # nothing is left in the browser after signing out
        return response

    @app.exception_handler(SignInFirst)
    def sign_in_first(request: Request, _: SignInFirst) -> Response:
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": "Sign in first."}, 401, {"WWW-Authenticate": "Bearer"})
        wanted = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse(f"/login?next={quote(wanted if request.method == 'GET' else '/')}", 303)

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

    def visible(user: User | None) -> list[str]:
        return [c for c in list_companies(companies) if user is None or c in user.roles]

    def decide(
        request: Request, company: str, item_id: int, action: str, actor: str, role: str, comment: str, seen: int | None = None
    ) -> Item:
        """With a login, the name and role in the form do not count."""
        profile, user = profile_of(company), request.state.user
        if user:
            actor, role = user.name, user.roles[company]
        elif profile.approval.four_eyes and action == "approve":
            raise NotAllowed("Two people have to take part here, which needs a login. Add users with: apmatch user add")
        return store.decide(profile, item_id, action, actor, role, comment, seen)

    def process(request: Request, company: str, filename: str, content: bytes) -> tuple[Item, bool]:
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
            return store.add(content, result, request.state.user and request.state.user.name), True

    def checked(company: str, item: Item, document: ExtractedDocument | None, with_all: bool) -> Result:
        """Compare with today's ERP data. Reads no file again, unless it could not be read before."""
        profile = profile_of(company)
        try:
            pipeline = Pipeline(profile, LLM.available(profile.llm) if use_llm else None)
            history = lambda vendor: store.queued(company, vendor, item.id, with_all)  # noqa: E731
            return pipeline.process(store.content(item), item.filename, history, document)
        except (ConfigError, DataError, LLMError) as exc:
            raise HTTPException(500, str(exc)) from exc

    def check_again(company: str, item_id: int) -> Item:
        """For example after a missing goods receipt was booked."""
        with locks[company]:
            item = item_of(company, item_id)
            if item.status not in UNDECIDED:
                raise NotAllowed("Only invoices that are still open can be checked again.")
            # Newer invoices did not count one that was blocked or had no vendor, so it has to look at them itself.
            with_all = item.result.vendor_id is None or item.result.decision.outcome is Outcome.REJECT
            result = checked(company, item, item.result.document, with_all)
            return store.update_result(item, result, with_all=with_all)

    def who(request: Request, actor: str) -> str:
        """With a login, the name in the form does not count."""
        name = request.state.user.name if request.state.user else " ".join(actor.split())
        if not name or not name.isprintable():
            raise NotAllowed("Enter your name. Every change is recorded.")
        return name

    def correct(request: Request, company: str, item_id: int, values: dict[str, str | None], actor: str, seen: int | None) -> Item:
        """Change what was read, and check the invoice with the new values."""
        actor = who(request, actor)
        with locks[company]:
            item = item_of(company, item_id)
            if item.status not in UNDECIDED:
                raise NotAllowed("Only invoices that are still open can be corrected.")
            store.still_as_seen(item_id, seen)
            document, changes = corrections.apply(item.result.document, values, actor)
            if not changes:
                raise CorrectionError("Nothing was changed.")
            stopped = [f.title for f in item.result.findings if f.severity is Severity.BLOCK]
            document.stopped_before = list(dict.fromkeys([*document.stopped_before, *stopped])) if document.corrections else []
            return store.update_result(item, checked(company, item, document, True), actor, changes, seen)

    def reopen(request: Request, company: str, item_id: int, actor: str, comment: str, seen: int | None = None) -> Item:
        actor, comment = who(request, actor), comment.strip()
        with locks[company]:
            item = item_of(company, item_id)
            store.may_reopen(item, actor, comment, seen)
            return store.reopen(item, checked(company, item, item.result.document, True), actor, comment, seen)

    def page(
        request: Request, name: str, company: str, status_code: int = 200, **context: object
    ) -> HTMLResponse:
        profile, user = profile_of(company), request.state.user
        names = []
        for key in visible(user):
            try:
                names.append((key, load_profile(companies / key).company.name))
            except ConfigError:
                names.append((key, f"{key} (settings have errors)"))
        base = {
            "profile": profile,
            "company": company,
            "companies": names,
            "user": user,
            "may_act": user is None or user.roles[company] != VIEWER,
        }
        return templates.TemplateResponse(request, name, {**base, **context}, status_code=status_code)

    # --- login ---

    def login_page(request: Request, next: str, name: str = "", error: str = "", status_code: int = 200) -> HTMLResponse:
        return templates.TemplateResponse(request, "login.html", {"next": next, "name": name, "error": error}, status_code)

    @app.get("/login", response_class=HTMLResponse, include_in_schema=False)
    def login_form(request: Request, next: str = "/") -> HTMLResponse:
        return login_page(request, next)

    @app.post("/login", include_in_schema=False, response_model=None)
    def sign_in(
        request: Request, name: Annotated[str, Form()], password: Annotated[str, Form()], next: Annotated[str, Form()] = "/"
    ) -> Response:  # fmt: skip
        try:
            secret = users.sign_in(name, password)
        except TooManyTries as exc:
            return login_page(request, next, name, str(exc), 429)
        if secret is None:
            return login_page(request, next, name, "The name or the password is wrong.", 401)
        inside = next.startswith("/") and next[1:2] not in ("/", "\\") and next.isprintable()  # no other website
        response = RedirectResponse(next if inside else "/", 303)
        response.set_cookie(
            COOKIE, secret, max_age=SESSION_HOURS * 3600, httponly=True, samesite="lax", secure=request.url.scheme == "https"
        )
        return response

    @app.post("/logout", include_in_schema=False)
    def sign_out(request: Request) -> RedirectResponse:
        if secret := request.cookies.get(COOKIE):
            users.sign_out(secret)
        response = RedirectResponse("/login", 303)
        response.delete_cookie(COOKIE)
        return response

    # --- pages ---

    @app.get("/", include_in_schema=False)
    def home(request: Request) -> RedirectResponse:
        known = visible(request.state.user)
        if not known:
            raise HTTPException(404, "There is no company here for you to see.")
        return RedirectResponse(f"/c/{known[0]}")

    def listing(request: Request, company: str, show: str, notes: list[str], q: str = "", status_code: int = 200) -> HTMLResponse:
        items = store.list(company)
        waiting = sorted(
            (i for i in items if i.status in UNDECIDED),
            key=lambda i: (i.result.decision.outcome.rank, i.result.payment_due or date.max),
        )
        done = [i for i in items if i.status not in UNDECIDED]
        holds = {i.id: store.waiting_for(i.id) for i in waiting if i.status == "on_hold"}
        exported = store.exported(company)
        if words := q.split():
            show, shown = "found", [i for i in [*waiting, *done] if _found(i, words)]
        else:
            shown = done[:LAST_DECIDED] if show == "done" else waiting
        return page(
            request, "queue.html", company, status_code, items=shown, show=show, q=q.strip(), limit=LAST_DECIDED,
            waiting=len(waiting), done=len(done), notes=notes, holds=holds, exported=exported, today=date.today(),
            to_export=sum(i.status == "approved" and i.id not in exported for i in done),
        )  # fmt: skip

    @app.get("/c/{company}", response_class=HTMLResponse, include_in_schema=False)
    def queue(
        request: Request, company: str, show: str = "open", q: str = "", added: int | None = None, known: int = 0, nothing_new: bool = False
    ) -> HTMLResponse:
        notes = [f"{added} added." + _were_here(known)] if added is not None else []
        if nothing_new:
            notes.append("Nothing new to export. Approved invoices are exported once.")
        return listing(request, company, show, notes, q)

    @app.post("/c/{company}/upload", include_in_schema=False, response_model=None)
    def upload_form(request: Request, company: str, files: Annotated[list[UploadFile], File()]) -> Response:
        """One bad file does not keep the others out."""
        profile_of(company)
        results, failed = [], []
        for file in files:
            name = file.filename or "invoice"
            try:
                results.append(process(request, company, name, file.file.read(MAX_BYTES + 1)))
            except HTTPException as exc:
                failed.append(f"{name} was not added. {exc.detail}")
            except Exception:
                log.exception("Could not process %s", name)
                failed.append(f"{name} was not added. The program failed on this file, and the server log says why.")
        added = sum(new for _, new in results)
        if failed:
            notes = [f"{added} added." + _were_here(len(results) - added)] if results else []
            return listing(request, company, "open", notes + failed, status_code=200 if results else 400)
        if len(results) == 1:
            item, new = results[0]
            return RedirectResponse(f"/c/{company}/invoices/{item.id}{'' if new else '?known=1'}", 303)
        return RedirectResponse(f"/c/{company}?added={added}&known={len(results) - added}", 303)

    def detail(
        request: Request,
        company: str,
        item_id: int,
        error: str = "",
        form: dict | None = None,
        known: bool = False,
        given: dict[str, str] | None = None,
        wrong: str = "",
    ) -> HTMLResponse:
        """`error` belongs to the decision, `wrong` to the correction. `given` is what was typed into the correction."""
        item, user = item_of(company, item_id), request.state.user
        invoice = item.result.document.invoice if item.result.document else None
        may_approve = True
        if user:
            try:
                check_authority(profile_of(company), item.result, user.roles[company])
            except NotAllowed:
                may_approve = False
        lines = list(zip(invoice.lines, item.result.matches, strict=True)) if invoice else []
        needed = required_role(profile_of(company), item.result)
        flagged: dict[int, set[str]] = {}  # line -> the columns that are wrong
        for f in item.result.findings:
            if f.line_no and f.severity is not Severity.INFO:
                flagged.setdefault(f.line_no, set()).add(WRONG_COLUMN.get(f.code, "item"))
        events = store.events(item_id)
        return page(
            request, "detail.html", company, 400 if error or wrong else 200, item=item, r=item.result, invoice=invoice,
            lines=lines, flagged=flagged, events=events, seen=events[-1].id, error=error, form=form or {}, known=known,
            values={**corrections.values_of(invoice), **(given or {})}, correcting=given is not None, wrong=wrong,
            fields=corrections,
            needed=needed, approver=or_higher(profile_of(company), needed), waiting_for=store.waiting_for(item_id),
            exported=store.exported(company).get(item_id), may_approve=may_approve, today=date.today(),
        )  # fmt: skip

    @app.get("/c/{company}/invoices/{item_id}", response_class=HTMLResponse, include_in_schema=False)
    def show_invoice(request: Request, company: str, item_id: ItemId, known: bool = False, order: str = "") -> HTMLResponse:
        """`order`: opens the correction with this order number filled in."""
        return detail(request, company, item_id, known=known, given={"po_numbers": order} if order else None)

    @app.post("/c/{company}/invoices/{item_id}", include_in_schema=False, response_model=None)
    def decide_form(
        request: Request, company: str, item_id: ItemId, action: Annotated[str, Form()], actor: Annotated[str, Form()] = "",
        role: Annotated[str, Form()] = "", comment: Annotated[str, Form()] = "", seen: Annotated[int | None, Form()] = None,
    ) -> Response:  # fmt: skip
        try:
            decide(request, company, item_id, action, actor, role, comment, seen)
        except NotAllowed as exc:
            return detail(
                request, company, item_id, str(exc), {"actor": actor, "role": role, "comment": comment}
            )
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.post("/c/{company}/invoices/{item_id}/check", include_in_schema=False, response_model=None)
    def check_form(request: Request, company: str, item_id: ItemId) -> Response:
        try:
            check_again(company, item_id)
        except NotAllowed as exc:
            return detail(request, company, item_id, str(exc))
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.post("/c/{company}/invoices/{item_id}/correct", include_in_schema=False, response_model=None)
    def correct_form(request: Request, company: str, item_id: ItemId, form: Annotated[dict[str, str], Depends(_form)]) -> Response:
        actor, seen = form.pop("actor", ""), form.pop("seen", "")
        try:
            correct(request, company, item_id, form, actor, int(seen) if re.fullmatch(r"[0-9]{1,18}", seen) else None)
        except Outdated as exc:  # with the old values filled in, saving again would undo the work of a colleague
            return detail(request, company, item_id, form={"actor": actor}, given={}, wrong=str(exc))
        except (NotAllowed, CorrectionError) as exc:
            return detail(request, company, item_id, form={"actor": actor}, given=form, wrong=str(exc))
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.post("/c/{company}/invoices/{item_id}/reopen", include_in_schema=False, response_model=None)
    def reopen_form(
        request: Request, company: str, item_id: ItemId, actor: Annotated[str, Form()] = "", comment: Annotated[str, Form()] = "",
        seen: Annotated[int | None, Form()] = None,
    ) -> Response:  # fmt: skip
        try:
            reopen(request, company, item_id, actor, comment, seen)
        except NotAllowed as exc:
            return detail(request, company, item_id, str(exc), {"actor": actor, "comment": comment})
        return RedirectResponse(f"/c/{company}/invoices/{item_id}", 303)

    @app.get("/c/{company}/invoices/{item_id}/file", include_in_schema=False)
    def original(company: str, item_id: ItemId) -> Response:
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

    @app.get("/c/{company}/figures", response_class=HTMLResponse, include_in_schema=False)
    def figures_page(request: Request, company: str) -> HTMLResponse:
        return page(request, "figures.html", company, f=figures(store, profile_of(company)))

    # --- API ---

    @app.get("/openapi.json", include_in_schema=False)
    def schema() -> JSONResponse:
        return JSONResponse(app.openapi())

    @app.get("/docs", include_in_schema=False)
    def api_docs() -> HTMLResponse:
        return get_swagger_ui_html(openapi_url="/openapi.json", title="apmatch API")

    @app.get("/api/companies")
    def api_companies(request: Request) -> list[str]:
        return visible(request.state.user)

    @app.post("/api/{company}/invoices", status_code=201)
    def api_process(
        request: Request, company: str, file: Annotated[UploadFile, File()], response: Response
    ) -> Item:
        """Process one PDF or e-invoice. Returns 200 with the earlier result if the same file is known."""
        item, new = process(request, company, file.filename or "invoice", file.file.read(MAX_BYTES + 1))
        if not new:
            response.status_code = 200
        return item

    @app.get("/api/{company}/invoices")
    def api_list(company: str, status: str | None = None) -> list[Item]:
        profile_of(company)
        return [i for i in store.list(company) if status in (None, i.status)]

    @app.get("/api/{company}/invoices/{item_id}")
    def api_get(company: str, item_id: ItemId) -> Item:
        return item_of(company, item_id)

    @app.post("/api/{company}/invoices/{item_id}/decision")
    def api_decide(
        request: Request, company: str, item_id: ItemId, action: Annotated[str, Form()], actor: Annotated[str, Form()] = "",
        role: Annotated[str, Form()] = "", comment: Annotated[str, Form()] = "", seen: Annotated[int | None, Form()] = None,
    ) -> Item:  # fmt: skip
        """`actor` and `role` are only used if there is no login."""
        item_of(company, item_id)
        try:
            return decide(request, company, item_id, action, actor, role, comment, seen)
        except NotAllowed as exc:
            raise HTTPException(403, str(exc)) from exc

    @app.post("/api/{company}/invoices/{item_id}/check")
    def api_check(company: str, item_id: ItemId) -> Item:
        """Check an open invoice again with current ERP data."""
        try:
            return check_again(company, item_id)
        except NotAllowed as exc:
            raise HTTPException(403, str(exc)) from exc

    @app.post("/api/{company}/invoices/{item_id}/correct")
    def api_correct(request: Request, company: str, item_id: ItemId, correction: CorrectionInput) -> Item:
        """Change what was read, and check the invoice again. The history keeps the old values."""
        try:
            return correct(request, company, item_id, correction.values, correction.actor, correction.seen)
        except NotAllowed as exc:
            raise HTTPException(403, str(exc)) from exc
        except CorrectionError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/api/{company}/invoices/{item_id}/reopen")
    def api_reopen(
        request: Request, company: str, item_id: ItemId, comment: Annotated[str, Form()] = "", actor: Annotated[str, Form()] = "",
        seen: Annotated[int | None, Form()] = None,
    ) -> Item:  # fmt: skip
        """Take a decision back, as long as the invoice was not exported."""
        item_of(company, item_id)
        try:
            return reopen(request, company, item_id, actor, comment, seen)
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
        return RedirectResponse(f"/c/{company}?show=done&nothing_new=1", 303)

    @app.get("/api/{company}/approved.csv")
    def api_approved(company: str) -> Response:
        """All approved documents with the time of their export, for example if a file was lost. Marks nothing."""
        profile_of(company)
        items = [i for i in reversed(store.list(company)) if i.status == "approved"]
        return _csv(items, store.exported(company), f"{company}-all-approved.csv")

    return app


def _were_here(number: int) -> str:
    return f" {number} {'was' if number == 1 else 'were'} already here." if number else ""


def _found(item: Item, words: list[str]) -> bool:
    """Every word has to occur in the vendor, a number, an order, the amount or the file name. 01026416 finds 010-26416."""
    inv = item.result.document.invoice if item.result.document else Invoice()
    texts = [item.result.vendor_name, item.result.vendor_id, inv.vendor_name, inv.invoice_number, *corrections.order_numbers(inv),
             None if inv.gross_total is None else fmt(inv.gross_total), item.filename]  # fmt: skip
    plain, codes = "\n".join(t for t in texts if t).casefold(), [compact(t) for t in texts]
    return all(w.casefold() in plain or (compact(w) and any(compact(w) in code for code in codes)) for w in words)


def _csv(items: list[Item], exported: dict[int, str], filename: str) -> Response:
    """Amounts of credit notes are negative, so that they are deducted."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["document_type", "vendor_id", "vendor", "invoice_number", "credits_invoice", "invoice_date", "due_date",
         "due_date_on_invoice", "currency", "net", "tax", "gross", "orders", "cost_centers", "exported_at",
         "suggested_account", "suggested_cost_center", "discount_until", "discount_percent", "discount_amount", "file"]
    )  # fmt: skip
    for item in items:
        if item.result.document is None:  # approved by a person although it could not be read. It must not get lost
            writer.writerow([*[None] * 14, exported.get(item.id), *[None] * 5, _safe_cell(item.filename)])
            continue
        inv = item.result.document.invoice
        credit = inv.doc_type == "credit_note"
        amounts = [_signed(inv, amount) for amount in (inv.net_total, inv.tax_total, inv.gross_total)]
        coding, saving = item.result.coding, item.result.saving
        row = [inv.doc_type, item.result.vendor_id, item.result.vendor_name, inv.invoice_number,
               inv.referenced_invoice if credit else None, inv.invoice_date, item.result.payment_due, inv.due_date,
               inv.currency, *amounts, " ".join(inv.po_numbers), " ".join(item.result.cost_centers),
               exported.get(item.id), coding and coding.account, coding and coding.cost_center,
               *((saving.until, saving.percent, saving.amount) if saving else (None, None, None)), item.filename]  # fmt: skip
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
