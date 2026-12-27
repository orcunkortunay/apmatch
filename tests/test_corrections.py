"""What people do by hand: correct a value, take a decision back, search, and add many files at once."""

from __future__ import annotations

import json
import re
from decimal import Decimal

import pytest
import yaml
from fastapi.testclient import TestClient

from apmatch.config import load_profile
from apmatch.connectors import DataError
from apmatch.corrections import CorrectionError, apply, values_of
from apmatch.extraction import extract
from apmatch.models import Correction, Invoice, InvoiceLine
from apmatch.second_check import second_check
from apmatch.web import app as web
from conftest import COMPANIES, EVALS, PASSWORD, TODAY
from test_app import codes, decide, exported
from test_login import add


def correct(client, item, values, actor="Ada", **more):
    body = json.dumps({"values": values, "actor": actor, **more})
    return client.post(f"/api/{item['company']}/invoices/{item['id']}/correct", content=body, headers={"Content-Type": "application/json"})


def reopen(client, item, comment="Wrong button", actor="Ada"):
    return client.post(f"/api/nordwerk/invoices/{item['id']}/reopen", data={"comment": comment, "actor": actor})


def outcome(item):
    return item["result"]["decision"]["outcome"]


def extract_again(item):
    """What was read before anybody changed something."""
    path = next(EVALS.glob(f"{item['company']}/{item['filename']}"))
    return extract(path.read_bytes(), path.name, load_profile(COMPANIES / item["company"]), None).invoice


def messages(item, code):
    return " ".join(f["message"] for f in item["result"]["findings"] if f["code"] == code)


# --- Correcting ---


@pytest.mark.parametrize("company", ["nordwerk", "brightdesk", "harborline"])
def test_saving_without_a_change_changes_nothing(company, pipeline):
    """The form sends every value back. None of them may come back different."""
    profile, seen = pipeline(company).profile, 0
    for path in sorted((EVALS / company).glob("*_*.*")):
        document = extract(path.read_bytes(), path.name, profile, None)
        again, changes = apply(document, values_of(document.invoice), "Ada")
        assert changes == [] and again.invoice == document.invoice, path.name
        seen += 1
    assert seen >= 50


def test_missing_order_number(client, send):
    item = send("nordwerk", "order_number_missing")
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    link = re.search(r'<a href="(\?order=(\d+))#correct">Use this order', page)
    form = client.get(f"/c/nordwerk/invoices/{item['id']}{link[1]}").text
    assert f'name="po_numbers" value="{link[2]}"' in form and "<details open>" in form
    fixed = correct(client, item, {"po_numbers": link[2]}).json()
    assert outcome(fixed) == "approve" and codes(fixed) == ["correction.order_added"]
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "Corrected by Ada" in page and f"Order: empty → {link[2]}" in page
    assert decide(client, item).status_code == 200
    (row,) = exported(client)
    assert row["orders"] == link[2]


def test_a_changed_value_goes_to_a_person(client, send):
    """Even one that is printed somewhere on the page: the invoice number 26 is part of many texts."""
    item = send("nordwerk", "clean")
    total = item["result"]["document"]["invoice"]["gross_total"]
    for values in ({"gross_total": "1000"}, {"invoice_number": "26"}, {"due_date": "2031-01-01"}, {"line.1.unit": "pallet"}, {"vendor_tax_id": ""}):
        changed = correct(client, item, values).json()
        assert outcome(changed) == "review" and "(Ada)" in messages(changed, "correction.compare"), values
        assert decide(client, item).status_code == 403  # not without a comment
        name = next(iter(values))
        read = values_of(extract_again(item))[name]
        back = correct(client, item, {name: read}, actor="Ben").json()  # as it was read: nothing left to report
        assert codes(back) == [] and back["result"]["document"]["corrections"] == [], values
    assert back["result"]["document"]["invoice"]["gross_total"] == total


def test_do_not_pay_stays_with_the_highest_role(client, send, case):
    """Whatever is changed: the reason stays visible, and the lowest role cannot approve."""
    send("nordwerk", "clean")
    data, _ = case("nordwerk", "clean")
    copy = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    stopped = [(copy, {"invoice_number": "26"}, "Duplicate invoice")]
    stopped += [(send("nordwerk", "addressed_to_someone_else"), {"buyer_name": "Nordwerk Maschinenbau GmbH"}, "")]
    stopped += [(send("nordwerk", "order_of_other_vendor"), {"po_numbers": "4500000010"}, "")]
    stopped += [(send("nordwerk", "bank_account_changed"), {"vendor_name": "", "vendor_tax_id": ""}, "ank account")]
    for item, values, why in stopped:
        assert outcome(item) == "reject"
        changed = correct(client, item, values).json()
        assert outcome(changed) != "approve", values
        text = messages(changed, "correction.compare")
        assert "not to be paid" in text and why in text, values
        again = client.post(f"/api/nordwerk/invoices/{item['id']}/check").json()
        assert again["result"]["document"]["stopped_before"], values
        assert decide(client, item, role="team_lead", comment="ok").status_code == 403, values
    assert decide(client, item, role="cfo", comment="Called them").status_code == 200

    bank = send("nordwerk", "iban_typo")
    for name in ("vendor_iban", "doc_type", "line.99.quantity", "nonsense"):
        answer = correct(client, bank, {name: "DE89370400440532013000"})
        assert answer.status_code == 400 and "cannot be corrected" in answer.json()["detail"]


def test_a_credit_note_stays_one(client, send):
    """Only the sign decides whether money is paid or deducted, so a typing mistake must not change it."""
    invoice, credit = send("nordwerk", "clean"), send("nordwerk", "credit_note")
    answer = correct(client, invoice, {"gross_total": "-100"})
    assert answer.status_code == 400 and "sign" in answer.json()["detail"]
    kind = credit["result"]["document"]["invoice"]
    assert kind["doc_type"] == "credit_note"
    changed = correct(client, credit, {"gross_total": str(Decimal(kind["gross_total"]) * 2)}).json()
    assert changed["result"]["document"]["invoice"]["doc_type"] == "credit_note"


def test_values_have_to_be_clear(client, send):
    item = send("nordwerk", "clean")
    for values, text in (
        ({"gross_total": "1,234"}, "without a comma"), ({"gross_total": "\u0663"}, "numbers like"), ({"line.1.quantity": "NaN"}, "numbers like"), ({"invoice_date": "03/04/2026"}, "2026-12-31"),
        ({"currency": "Euro"}, "three letters"), ({"line.1.quantity": ""}, "quantity missing"), ({"line.new.description": "Bolt"}, "missing"),
        ({"vendor_name": "x" * 301}, "too long"), ({}, "Nothing was changed"), ({"invoice_date": "9999-12-31"}, "2026-12-31"),
        ({"invoice_date": "2026-02-30"}, "does not exist"), ({"vendor_name": "a\ud800"}, "cannot be used"),
    ):  # fmt: skip
        answer = correct(client, item, values)
        assert answer.status_code == 400 and text in answer.json()["detail"], values
    assert correct(client, item, {"currency": "USD"}, actor=" ").status_code == 403
    page = client.post(f"/c/nordwerk/invoices/{item['id']}/correct", data={"gross_total": "<b>12,5", "actor": "Ada", "seen": "1"})
    assert page.status_code == 400 and 'value="&lt;b&gt;12,5"' in page.text and 'value="Ada"' in page.text


def test_lines_and_charges(client, send):
    item = send("nordwerk", "clean")
    first = item["result"]["document"]["invoice"]["lines"][0]
    more = {"description": "Bolt", "quantity": "2", "unit": "ea", "unit_price": "1.50", "line_total": "3", "sku": "", "tax_rate": "19"}
    wider = correct(client, item, {f"line.new.{k}": v for k, v in more.items()} | {"charge.new.description": "Freight", "charge.new.amount": "9.9"}).json()
    invoice = wider["result"]["document"]["invoice"]
    number = max(x["line_no"] for x in invoice["lines"])
    assert invoice["lines"][-1]["description"] == "Bolt" and invoice["charges"] == [{"description": "Freight", "amount": "9.9"}]
    assert {"arithmetic.totals", "line.not_on_order"} <= set(codes(wider)) and "Freight 9.90" in messages(wider, "correction.compare")
    empty = {f"line.{number}.{k}": "" for k in more} | {"charge.1.description": "", "charge.1.amount": ""}
    back = correct(client, item, empty).json()
    assert back["result"]["document"]["invoice"]["lines"][0] == first and codes(back) == []
    correct(client, item, {f"line.new.{k}": v for k, v in more.items()})
    correct(client, item, {f"line.{number}.quantity": "5"})  # added, changed and removed again: nothing is left of it
    assert codes(correct(client, item, {f"line.{number}.{k}": "" for k in more}).json()) == []


def test_an_ambiguous_date_is_settled(pipeline, case):
    run = pipeline("nordwerk")
    data, name = case("nordwerk", "clean")
    document = extract(data, name, run.profile, None)
    document.invoice.invoice_date, printed = None, document.invoice.invoice_date
    document.warnings = ["Invoice date: unrecognised or ambiguous date: '03/04/2026'.", "Could not read a table row: x"]
    fixed, _ = apply(document, {"invoice_date": str(printed)}, "Ada")
    warned = [f.message for f in run.process(data, name, None, fixed).findings if f.code == "extraction.warning"]
    assert warned == ["Could not read a table row: x"] and document.invoice.invoice_date is None
    emptied, _ = apply(fixed, {"invoice_date": ""}, "Ada")  # then it is as unclear as before
    warned = [f.message for f in run.process(data, name, None, emptied).findings if f.code == "extraction.warning"]
    assert len(warned) == 2 and emptied.corrections == []


def test_typed_in_values_are_not_blamed_on_the_model(pipeline, case):
    run = pipeline("nordwerk")
    data, name = case("nordwerk", "order_number_missing")
    document = extract(data, name, run.profile, None)
    document.method = "llm"
    fixed, _ = apply(document, {"po_numbers": "4500000023"}, "Ada")
    assert [f.code for f in run.process(data, name, None, fixed).findings] == ["correction.order_added"]


def test_the_old_order_number_leaves_the_lines_too(pipeline, case):
    run = pipeline("nordwerk")
    data, name = case("nordwerk", "clean")
    document = extract(data, name, run.profile, None)
    right = document.invoice.po_numbers[0]
    document.invoice.po_numbers, document.invoice.lines[0].po_number, document.invoice.lines[0].po_line = [], "999", 10
    assert "order.not_found" in [f.code for f in run.process(data, name, None, document).findings]
    fixed, changes = apply(document, {"po_numbers": right}, "Ada")
    assert [(c.before, c.after) for c in changes] == [("999", right)]
    assert [f.code for f in run.process(data, name, None, fixed).findings] == ["correction.compare"]


def test_an_unreadable_file_can_be_typed_in(client):
    def broken(name):
        return client.post("/api/nordwerk/invoices", files={"file": (name, f"<Invoice><broken>{name}".encode())}).json()

    values = {"vendor_name": "Hartmann Verbindungstechnik GmbH", "invoice_number": "H-1", "invoice_date": "2026-12-01", "buyer_name": "Nordwerk Maschinenbau GmbH",
              "currency": "eur", "net_total": "100", "tax_total": "19", "gross_total": "119"}  # fmt: skip
    first, second = broken("a.xml"), broken("b.xml")
    assert "Type in the invoice" in client.get(f"/c/nordwerk/invoices/{first['id']}").text
    typed = correct(client, first, values).json()
    assert outcome(typed) == "review" and "(Ada)" in messages(typed, "correction.compare")
    assert "duplicate.exact" in codes(correct(client, second, values).json())
    decide(client, first, comment="Compared with the paper")
    (row,) = exported(client)
    assert (row["vendor_id"], row["gross"], row["currency"]) == ("V-10010", "119", "EUR")


def test_the_second_check_hears_of_it(pipeline, case):
    """Otherwise the model would object that no order number is printed."""
    run = pipeline("nordwerk")
    data, name = case("nordwerk", "clean")
    ctx, _ = run._context(extract(data, name, run.profile, None), None)
    asked = []

    class Fake:
        def parse(self, model, system, content, effort):
            asked.append(content[-1]["text"])
            return model(answer="pay", reason="", policy=None, team="accounts_payable", only_sums=False)

    second_check(data, ctx, run.connector, Fake(), TODAY)
    ctx.document.corrections = [Correction(field="po_numbers", label="order", after="4500000001", by="Ada")]
    second_check(data, ctx, run.connector, Fake(), TODAY)
    assert "colleague" not in asked[0] and "A colleague corrected" in asked[1] and "order: 4500000001" in asked[1] and "Ada" not in asked[1]


def test_whoever_corrected_cannot_approve(visit, case, company_copy, known):
    folder = company_copy("nordwerk")
    settings = yaml.safe_load((folder / "company.yaml").read_text(encoding="utf-8"))
    settings["approval"]["four_eyes"] = True
    (folder / "company.yaml").write_text(yaml.safe_dump(settings), encoding="utf-8")
    known.save("Cem", {"nordwerk": "cfo"}, PASSWORD)
    ben, ada, cem = (visit(name, companies=folder.parent) for name in ("Ben", "Ada", "Cem"))
    item = add(ben, case, "order_number_missing").json()
    fixed = correct(ada, item, {"po_numbers": "4500000023"}, actor="Somebody else").json()
    assert "(Ada)" in messages(fixed, "correction.order_added")
    url = f"/api/nordwerk/invoices/{item['id']}/decision"
    assert "You corrected" in ada.post(url, data={"action": "approve"}).json()["detail"]
    assert cem.post(url, data={"action": "approve"}).status_code == 200


def test_nobody_decides_about_something_unseen(client, send):
    item = send("nordwerk", "clean")
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    seen = re.search(r'name="seen" value="(\d+)"', page)[1]
    correct(client, item, {"gross_total": "1"})
    form = {"action": "approve", "actor": "Cem", "role": "cfo", "comment": "ok", "seen": seen}
    late = client.post(f"/c/nordwerk/invoices/{item['id']}", data=form)
    assert late.status_code == 400 and "in the meantime" in late.text
    late = client.post(f"/c/nordwerk/invoices/{item['id']}/correct", data={"gross_total": "2", "actor": "Cem", "seen": seen})
    assert late.status_code == 400 and "in the meantime" in late.text
    assert 'name="gross_total" value="1.00"' in late.text  # not the old values: saving again would undo the first change
    fresh = re.search(r'name="seen" value="(\d+)"', late.text)[1]
    assert client.post(f"/c/nordwerk/invoices/{item['id']}", data={**form, "seen": fresh}).status_code == 303


# --- Taking a decision back ---


def test_a_wrong_button_can_be_undone(client, send):
    item = send("nordwerk", "clean")
    assert reopen(client, item).status_code == 403  # nothing was decided yet
    decide(client, item, "reject", comment="oops")
    assert "Undo this decision" in client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert correct(client, item, {"currency": "USD"}).status_code == 403
    assert reopen(client, item, comment=" ").status_code == 403 and reopen(client, item, actor="").status_code == 403
    assert reopen(client, item).json()["status"] == "open"
    assert decide(client, item).json()["status"] == "approved"
    assert reopen(client, item, "Wrong invoice").json()["status"] == "open"
    assert exported(client) == []
    decide(client, item)
    assert len(exported(client)) == 1
    refused = reopen(client, item)
    assert refused.status_code == 403 and "already exported" in refused.json()["detail"]
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "Undo this decision" not in page and "Reopened by Ada" in page and "Wrong invoice" in page


def test_reopened_invoices_are_checked_again(client, send, case):
    first = send("nordwerk", "clean")
    decide(client, first, "return", comment="Wrong version")
    data, _ = case("nordwerk", "clean")
    second = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    decide(client, second)
    assert "duplicate.exact" in codes(reopen(client, first).json())
    refused = decide(client, first, comment="pay both")
    assert refused.status_code == 403 and "already approved" in refused.json()["detail"]


def test_two_versions_are_never_both_ready(client, send, case):
    """The first one was rejected when the second one came. After the undo they have to know of each other."""
    first = send("nordwerk", "clean")
    decide(client, first, "reject", comment="oops")
    data, _ = case("nordwerk", "clean")
    second = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    assert outcome(second) == "approve"
    assert "duplicate.exact" in codes(reopen(client, first).json())
    assert "duplicate.exact" in codes(client.post(f"/api/nordwerk/invoices/{first['id']}/check").json())
    assert outcome(client.post(f"/api/nordwerk/invoices/{second['id']}/check").json()) == "approve"  # only one of them
    decide(client, second, "return", comment="This one is the copy")
    assert outcome(client.post(f"/api/nordwerk/invoices/{first['id']}/check").json()) == "approve"


def test_a_corrected_vendor_is_compared_with_newer_invoices(client, case):
    data, _ = case("nordwerk", "clean")
    unreadable = client.post("/api/nordwerk/invoices", files={"file": ("a.xml", b"<Invoice><broken>")}).json()
    readable = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data)}).json()
    assert outcome(readable) == "approve"
    values = values_of(Invoice.model_validate(readable["result"]["document"]["invoice"]))
    typed = {name: text for name, text in values.items() if "." not in name}
    assert "duplicate.exact" in codes(correct(client, unreadable, typed).json())


def test_an_unblocked_invoice_looks_at_newer_ones(client, send, case, company_copy):
    """While its vendor was unknown, nothing was compared with it."""
    folder = company_copy("nordwerk")
    app = TestClient(web.create_app(folder.parent, folder.parent / "store", use_llm=False), "http://localhost", follow_redirects=False)
    vendors = folder / "data" / "LFA1.csv"
    known = vendors.read_text(encoding="utf-8")
    vendors.write_text("\n".join(x for x in known.splitlines() if "Hartmann" not in x) + "\n", encoding="utf-8")
    data, _ = case("nordwerk", "clean")
    first = app.post("/api/nordwerk/invoices", files={"file": ("a.pdf", data)}).json()
    vendors.write_text(known, encoding="utf-8")
    second = app.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    assert outcome(first) != "approve" and outcome(second) == "approve"
    assert "duplicate.exact" in codes(app.post(f"/api/nordwerk/invoices/{first['id']}/check").json())


def test_a_failed_check_leaves_the_decision(client, send, monkeypatch):
    item = send("nordwerk", "clean")
    decide(client, item, "reject", comment="oops")

    def fail(*_args, **_more):
        raise DataError("vendors.csv is locked")

    monkeypatch.setattr(web, "Pipeline", fail)
    assert reopen(client, item).status_code == 500
    assert client.get("/api/nordwerk/invoices").json()[0]["status"] == "rejected"


def test_undo_in_the_browser(client, send):
    item = send("nordwerk", "clean")
    decide(client, item, "reject", comment="oops")
    url = f"/c/nordwerk/invoices/{item['id']}/reopen"
    page = client.post(url, data={"actor": "Ada", "comment": ""})
    assert page.status_code == 400 and "Say why" in page.text and 'value="Ada"' in page.text
    assert client.post(url, data={"actor": "Ada", "comment": "Wrong button"}).status_code == 303
    assert client.get("/api/nordwerk/invoices").json()[0]["status"] == "open"


# --- Searching and adding ---


def found(client, text):
    page = client.get("/c/nordwerk", params={"q": text}).text
    return re.findall(r'class="row" href="/c/nordwerk/invoices/(\d+)', page), page


def test_search(client, send):
    clean, price, order = (send("nordwerk", name) for name in ("clean", "price_too_high", "order_number_missing"))
    decide(client, clean)
    invoice = price["result"]["document"]["invoice"]
    for text in (invoice["invoice_number"], invoice["invoice_number"].replace("-", ""), invoice["po_numbers"][0], invoice["gross_total"],
                 f"{Decimal(invoice['gross_total']):,.2f}", f"{Decimal(invoice['gross_total']):.2f}", f"hartmann {invoice['invoice_number']}"):  # fmt: skip
        assert found(client, text)[0] == [str(price["id"])], text
    everything, page = found(client, "HARTMANN")
    assert set(everything) == {str(x["id"]) for x in (clean, price, order)} and everything[-1] == str(clean["id"])
    assert "3 found for" in page and "Approved" in page and "Waiting: " in page
    nothing, page = found(client, "<script>")
    assert nothing == [] and "0 found" in page and "<script>" not in page
    assert found(client, "...")[0] == [] and len(found(client, " ")[0]) == 2  # nothing entered: the normal list


def test_only_the_last_decisions_are_listed(client, send, monkeypatch):
    monkeypatch.setattr(web, "LAST_DECIDED", 1)
    for name in ("clean", "two_orders"):
        decide(client, send("nordwerk", name))
    page = client.get("/c/nordwerk?show=done").text
    assert len(re.findall(r'class="row"', page)) == 1 and "These are the last 1" in page and "Export approved (2)" in page
    assert len(found(client, "_clean.pdf")[0]) == len(found(client, "_two_orders.pdf")[0]) == 1  # searching finds the older one


def test_one_bad_file_does_not_stop_the_others(client, case, monkeypatch):
    def upload(*files):
        return client.post("/c/nordwerk/upload", files=[("files", f) for f in files])

    good = [(name, data) for data, name in (case("nordwerk", n) for n in ("clean", "price_too_high"))]
    page = upload(good[0], ("<empty>.pdf", b""), good[1])
    assert page.status_code == 200 and "2 added." in page.text
    assert "&lt;empty&gt;.pdf was not added. The file is empty." in page.text
    assert len(client.get("/api/nordwerk/invoices").json()) == 2
    again = upload(*good)
    assert again.headers["location"] == "/c/nordwerk?added=0&known=2"
    assert "0 added. 2 were already here." in client.get(again.headers["location"]).text
    assert upload(("empty.pdf", b"")).status_code == 400

    def crash(*_args, **_more):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(web, "Pipeline", crash)
    page = upload(("new.pdf", b"%PDF new"), good[0])
    assert page.status_code == 200 and "new.pdf was not added" in page.text and "secret detail" not in page.text


def test_an_unusual_line_does_not_stop_a_correction(pipeline, case):
    """Discounts in e-invoices give prices with many digits, and descriptions may be long or missing."""
    data, name = case("nordwerk", "clean")
    document = extract(data, name, pipeline("nordwerk").profile, None)
    odd = {"quantity": 3, "unit_price": "3.33333333333", "line_total": 10}
    document.invoice.lines += [InvoiceLine(line_no=8, description="x\ny" * 200, **odd), InvoiceLine(line_no=9, description="", **odd)]
    form = values_of(document.invoice) | {"due_date": "2027-01-31"}
    assert not any("\n" in text for text in form.values())
    fixed, changes = apply(document, form, "Ada")
    assert [c.field for c in changes] == ["due_date"] and fixed.invoice.lines == document.invoice.lines


def test_numbers_that_are_too_large(client, send):
    item = send("nordwerk", "clean")
    assert client.get("/api/nordwerk/invoices/" + "9" * 20).status_code == 422
    form = {"actor": "Ada", "due_date": "2027-01-31"}
    assert client.post(f"/c/nordwerk/invoices/{item['id']}/correct", data={**form, "seen": "9" * 5000}).status_code == 303
    assert correct(client, item, {"due_date": "2027-01-30"}, actor="A\ud800").status_code == 403


def test_apply_keeps_the_original(pipeline, case):
    data, name = case("nordwerk", "clean")
    document = extract(data, name, pipeline("nordwerk").profile, None)
    before = document.model_dump()
    first, _ = apply(document, {"line.1.quantity": "7", "invoice_number": "A"}, "Ada")
    second, changes = apply(first, {"invoice_number": "B"}, "Ben")
    assert document.model_dump() == before
    assert [(c.before, c.after, c.by) for c in changes] == [("A", "B", "Ben")]
    kept = next(c for c in second.corrections if c.field == "invoice_number")
    assert (kept.before, kept.after, kept.by) == (document.invoice.invoice_number, "B", "Ben")
    with pytest.raises(CorrectionError):
        apply(document, {"line.1.po_number": "1"}, "Ada")
