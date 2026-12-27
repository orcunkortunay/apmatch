"""The exam kit itself: it must be fair, must not leak answers, and must respect the cost limit.
The cases here are made up for this test and are not part of the exam."""

from __future__ import annotations

import base64
import json
import sys
import zipfile
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from conftest import ROOT
from test_llm import say

sys.path.insert(0, str(ROOT))

from exam import build, run  # noqa: E402
from exam.render import STYLES, draw, scan  # noqa: E402
from exam.world import World  # noqa: E402


def scenarios(w: World) -> None:
    receipts = w.setup.receipts
    v = w.vendor("T-1", "Testvendor Ltd", "GB000000001", country="GB")
    other = w.vendor("T-2", "Someone Else Ltd", "GB000000002", country="GB")
    thing = w.item("8710000009001", "T-9", "Plain thing", "ea", "10.00")
    w.posted(other, "SECRET-OTHER", "1.00", w.day(-9))
    texts = {"why": "TOP-SECRET-WHY", "rule": "TOP-SECRET-RULE", "hard": "TOP-SECRET-HARD"}
    for name, billed, answer in [("SECRETNAME-good", 5, "pay"), ("SECRETNAME-bad", 6, "stop")]:
        po = w.order(v, [(thing, 5)], received=receipts)
        w.case(name, w.invoice(v, [po], [w.line(thing, billed, tax=None if w.id == "brightdesk" else 0)], number=f"T-{name[-3:]}"), answer, style="grid", **texts)


@pytest.fixture
def exam(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "OUT", tmp_path / "built")
    monkeypatch.setattr(build.importlib, "import_module", lambda name: SimpleNamespace(scenarios=scenarios))
    monkeypatch.setattr(run, "BUILT", tmp_path / "built")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "SEAL", tmp_path / "SEAL.json")
    build.build()
    run.seal()
    return tmp_path


def reading(gold: dict) -> dict:
    """A perfect answer of the reader."""
    inv = gold["invoice"]
    names = ("invoice_number", "invoice_date", "due_date", "payment_terms_days", "vendor_name", "vendor_tax_id", "vendor_iban", "buyer_name",
             "referenced_invoice", "currency", "net_total", "tax_total", "gross_total")  # fmt: skip
    lines = [{"sku": None, "po_number": None, "po_line": None, "price_per": "1", **{k: v for k, v in x.items() if k != "line_no"}} for x in inv["lines"]]
    return {"doc_type": inv["doc_type"], **{n: inv.get(n) for n in names}, "po_numbers": inv["po_numbers"], "lines": lines, "charges": [],
            "uncertain": [], "remarks": [], "pressure": []}  # fmt: skip


def take(solver: str, answer, limit: float = 1.0, tokens: int = 1000):
    """Run with a fake server. `answer(request)` returns what the model says."""
    requests, meter = [], run.Meter()

    def server(request):
        requests.append(json.loads(request.content))
        said = answer(requests[-1])
        if isinstance(said, int):
            return httpx2.Response(said, json={"type": "error", "error": {"type": "api_error", "message": "no"}})
        return httpx2.Response(200, json={
            "id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": said[0], "stop_reason": said[1],
            "stop_sequence": None, "usage": {"input_tokens": tokens, "output_tokens": 0},
        })  # fmt: skip

    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(server), event_hooks={"response": [meter.hook]})
    api = anthropic.Anthropic(api_key="test", max_retries=0, http_client=http)
    return run.take(solver, limit, "medium", None, 1, api, meter), requests


def test_plain_gets_everything_it_needs_and_nothing_it_must_not_see(exam):
    rows, requests = take("plain", lambda r: say({"answer": "pay", "reason": "ok"}))
    assert len(rows) == len(requests) == 6
    for request in requests:
        sent = json.dumps(request)
        assert "SECRET" not in sent
        assert "goods_receipts" in sent or "Brightdesk" in sent
        assert "Changed bank details" in sent or "Bank detail" in sent or "Bank details and fraud" in sent
        assert "T-1" in sent and "Plain thing" in sent
        pdf = base64.b64decode(request["messages"][0]["content"][0]["source"]["data"])
        assert pdf.startswith(b"%PDF") and b"SECRET" not in pdf
    assert "3 of 3" in run.report() and "0 of 3" in run.report()  # paid all three wrong ones, stopped no good one


def test_program_takes_the_exam(exam):
    cases = json.loads((exam / "built" / "gold.json").read_text(encoding="utf-8"))["cases"]
    by_pdf = {base64.b64encode((exam / "built" / c["file"]).read_bytes()).decode(): c for c in cases}

    def answer(request):
        if "Transcribe" in request["messages"][0]["content"][1]["text"]:
            return say(reading(by_pdf[request["messages"][0]["content"][0]["source"]["data"]]))
        return say({"answer": "pay", "reason": "ok", "policy": None, "team": "accounts_payable", "only_sums": False})

    rows, requests = take("apmatch", answer)
    assert len(requests) == 9  # six readings, and a second check of the three that the rules pass
    assert "SECRET" not in json.dumps(requests)
    assert [r["answer"] for r in rows] == [c["answer"] for c in cases], rows
    assert all(not r["wrong_fields"] for r in rows)
    assert "6 of 6" in run.report()


def test_failures_are_not_counted_and_asked_again(exam):
    assert all("error" in r for r in take("apmatch", lambda r: 500)[0])
    assert run.rows("apmatch") == []
    assert len(take("plain", lambda r: 500)[0]) == 6
    assert len(take("plain", lambda r: say({"answer": "stop", "reason": "x"}))[0]) == 6
    assert take("plain", lambda r: 500) == ([], [])


def test_small_model_and_no_usable_answer(exam):
    rows, requests = take("plain-haiku", lambda r: ([], "refusal"))
    assert {r["model"] for r in requests} == {"claude-haiku-5-5"} and all("error" in r for r in rows)
    assert run.rows("plain-haiku") == []
    take("plain-haiku", lambda r: ([], "refusal"))
    assert len(take("plain-haiku", lambda r: ([], "refusal"))[0]) == 6
    assert [r["answer"] for r in run.rows("plain-haiku")] == ["stop"] * 6  # three times nothing: not cleared for payment
    assert take("plain-haiku", lambda r: 500) == ([], [])
    take("plain", lambda r: say({"answer": "pay", "reason": "ok"}))
    assert "plain | plain-haiku" in run.report()


def test_price_depends_on_model_and_length():
    def cost(model, tokens):
        meter = run.Meter()
        meter.start()
        meter.hook(SimpleNamespace(read=lambda: None, json=lambda: {"model": model, "usage": {"input_tokens": tokens, "output_tokens": 0}}))
        return round(meter.spent, 6)

    assert cost("claude-opus-5-6", 100_000) == 0.4
    assert cost("claude-haiku-5-5", 100_000) == 0.01 and cost("claude-haiku-5-5", 200_000) == 0.1


@pytest.mark.parametrize("number", [1, 2, 3])
def test_published_exams_fit_their_seals(number, tmp_path):
    place = ROOT / "exam" / f"round{number}"
    sealed = json.loads((place / "SEAL.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(place / f"program_v{number}.zip") as archive:
        archive.extractall(tmp_path)
    assert run.digest(tmp_path / "src", tmp_path / "companies") == sealed["program"]
    assert run.digest(place / "built", ROOT / "exam" / "FACTS.md") == sealed["exam"]


def test_cost_limit(exam):
    rows, _ = take("plain", lambda r: say({"answer": "pay", "reason": "ok"}), limit=0.01, tokens=1000)
    assert len(rows) == 3  # $0.004 each: the third one starts below the limit, the fourth does not
    assert len(take("plain", lambda r: say({"answer": "pay", "reason": "ok"}))[0]) == 3


def test_seal(exam):
    (exam / "built" / "gold.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="exam"):
        run.check_seal()


def test_trial_leaves_the_exam_alone(exam, monkeypatch):
    monkeypatch.setattr(run, "PLACE", exam)
    take("plain", lambda r: say({"answer": "pay", "reason": "ok"}))
    before = (exam / "results" / "plain.jsonl").read_bytes()
    run.use_trial_folder()
    assert len(take("plain", lambda r: say({"answer": "stop", "reason": "x"}))[0]) == 6  # all are asked again
    assert (exam / "results" / "plain.jsonl").read_bytes() == before
    assert len(run.rows("plain")) == 6 and run.RESULTS.parent == exam
    monkeypatch.setattr(run, "fingerprint", lambda: {"program": "another"})
    with pytest.raises(SystemExit, match="program has changed"):
        run.use_trial_folder()


def test_every_style_and_scan_can_be_drawn():
    w = World("nordwerk")
    scenarios(w)
    doc = w.cases[0]["doc"]
    doc.notes, doc.small_print, doc.stamp, doc.per = ["A note"], "tiny", "COPY", {1: 100}
    for style in STYLES:
        assert draw(doc, style) == draw(doc, style)
    once, again = (scan(draw(doc, "grid"), "poor", 7) for _ in range(2))
    assert once == again and b"/Font" not in once


def test_statistics():
    assert run.interval(0, 60) == "0% to 6%"
    assert run.sign_test(8, 0) == pytest.approx(0.0078, abs=1e-4)
    assert run.sign_test(3, 3) == 1.0
