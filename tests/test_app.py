from __future__ import annotations

import csv
import io
import re
import sqlite3
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from apmatch.store import Store
from apmatch.web import app as web
from conftest import COMPANIES, TODAY


@pytest.fixture
def client(tmp_path, monkeypatch):
    real = web.Pipeline
    monkeypatch.setattr(web, "Pipeline", lambda profile, llm=None: real(profile, llm, TODAY))
    return TestClient(web.create_app(COMPANIES, tmp_path, use_llm=False), follow_redirects=False)


@pytest.fixture
def send(client, case):
    def upload(company, name):
        data, filename = case(company, name)
        response = client.post(f"/api/{company}/invoices", files={"file": (filename, data)})
        assert response.status_code in (200, 201), response.text
        return response.json()

    return upload


def decide(client, item, action="approve", role="cfo", actor="A. Reviewer", comment="", company="nordwerk"):
    form = {"action": action, "actor": actor, "role": role, "comment": comment}
    return client.post(f"/api/{company}/invoices/{item['id']}/decision", data=form)


def codes(item):
    return [f["code"] for f in item["result"]["findings"]]


def test_same_file_twice_is_one_entry(client, send):
    assert send("nordwerk", "clean")["id"] == send("nordwerk", "clean")["id"]
    assert len(client.get("/api/nordwerk/invoices").json()) == 1


def test_same_invoice_in_another_file_is_a_duplicate(client, send, case):
    send("nordwerk", "clean")
    data, _ = case("nordwerk", "clean")
    second = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    assert "duplicate.exact" in codes(second)


def test_corrected_resubmission(client, send, case):
    """A rejected invoice may come back under the same number, but both can never be paid."""
    first = send("nordwerk", "clean")
    data, _ = case("nordwerk", "clean")
    second = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    assert decide(client, first).status_code == 200
    refused = decide(client, second, comment="override")
    assert refused.status_code == 403 and "already approved" in refused.json()["detail"]


def test_check_again_after_the_first_was_returned(client, send, case):
    first = send("nordwerk", "clean")
    data, _ = case("nordwerk", "clean")
    second = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    decide(client, first, "return", comment="Wrong version")
    again = client.post(f"/api/nordwerk/invoices/{second['id']}/check").json()
    assert again["result"]["decision"]["outcome"] == "approve"
    # The original is no longer open, so it cannot be checked again.
    assert client.post(f"/api/nordwerk/invoices/{first['id']}/check").status_code == 403


def test_check_again_does_not_blame_the_older_copy(client, send, case):
    first = send("nordwerk", "clean")
    data, _ = case("nordwerk", "clean")
    client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")})
    again = client.post(f"/api/nordwerk/invoices/{first['id']}/check").json()
    assert again["result"]["decision"]["outcome"] == "approve"


def test_approval_limits(client, send):
    item = send("nordwerk", "small_percent_large_sum")  # EUR 15,089 gross
    assert decide(client, item, role="head_of_department", comment="ok").status_code == 403
    assert decide(client, item, role="stranger", comment="ok").status_code == 403
    assert decide(client, item, role="cfo").status_code == 403  # findings need a comment
    assert decide(client, item, role="cfo", actor=" ", comment="ok").status_code == 403
    assert decide(client, item, role="cfo", comment="Agreed with the vendor").json()["status"] == "approved"
    assert decide(client, item, "reject", comment="too late").status_code == 403


def test_rejected_recommendation_needs_the_highest_role(client, send):
    item = send(
        "nordwerk", "bank_account_changed"
    )  # EUR 3,941: a head of department could approve the amount
    assert decide(client, item, role="head_of_department", comment="ok").status_code == 403
    assert decide(client, item, role="cfo", comment="Confirmed by phone").status_code == 200


def test_export_contains_only_approved_invoices(client, send):
    decide(client, send("nordwerk", "clean"))
    decide(client, send("nordwerk", "no_invoice_number"), "reject", comment="no number")
    send("nordwerk", "two_orders")
    rows = client.post("/api/nordwerk/export").text.strip().splitlines()
    assert len(rows) == 2 and "V-10010" in rows[1]


def exported(client, company="nordwerk"):
    return list(csv.DictReader(io.StringIO(client.post(f"/api/{company}/export").text)))


def test_every_invoice_is_exported_once(client, send):
    item = send("nordwerk", "clean")
    decide(client, item, actor="A. Keller")
    assert "part of the next export" in client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert len(exported(client)) == 1
    assert exported(client) == []
    answer = client.post("/c/nordwerk/export", follow_redirects=True)
    assert "Nothing new to export" in answer.text and "Approved, exported" in answer.text
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "It was exported on" in page and "A. Keller decided this" in page
    decide(client, send("nordwerk", "two_orders"))
    assert len(list(csv.DictReader(io.StringIO(client.post("/c/nordwerk/export").text)))) == 1
    everything = list(csv.DictReader(io.StringIO(client.get("/api/nordwerk/approved.csv").text)))
    assert len(everything) == 2 and all(row["exported_at"] for row in everything)


def test_credit_notes_are_deducted_not_paid(client, send):
    item = send("nordwerk", "credit_note")
    amount = client.get("/c/nordwerk").text
    assert "Credit note</span>" in amount and re.search(r"-[\d.,]+ EUR", amount)
    decide(client, item)
    (row,) = exported(client)
    assert row["document_type"] == "credit_note" and row["credits_invoice"]
    assert Decimal(row["gross"]) < 0 and Decimal(row["net"]) + Decimal(row["tax"]) == Decimal(row["gross"])


def test_export_uses_the_agreed_terms(client, send):
    item = send("harborline", "terms_too_short")
    decide(client, item, role="managing_director", comment="Paid on the agreed date", company="harborline")
    (row,) = exported(client, "harborline")
    assert (row["due_date_on_invoice"], row["due_date"]) == ("2026-12-19", "2027-01-23")  # 10 days asked, 45 agreed


def test_on_hold(client, send, case):
    item = send("nordwerk", "short_delivery")
    assert decide(client, item, "hold").status_code == 403  # what are we waiting for?
    assert decide(client, item, "hold", comment="Waiting for Receiving").json()["status"] == "on_hold"
    assert "On hold: Waiting for Receiving" in client.get("/c/nordwerk").text
    # Still undecided: not exported, checked again on request, and a second copy is a duplicate.
    assert exported(client) == []
    assert client.post(f"/api/nordwerk/invoices/{item['id']}/check").status_code == 200
    assert "On hold: Waiting for Receiving" in client.get(f"/c/nordwerk/invoices/{item['id']}").text
    data, _ = case("nordwerk", "short_delivery")
    copy = client.post("/api/nordwerk/invoices", files={"file": ("b.pdf", data + b"\n% copy")}).json()
    assert "duplicate.exact" in codes(copy)
    assert decide(client, item, comment="All 100 arrived").json()["status"] == "approved"


def test_serious_findings_come_first(client, send):
    item = send("nordwerk", "price_and_bank_fraud")
    text = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert text.index("Bank account not on file") < text.index("Price above the order")
    assert "Do not pay" in text and "Approval needs: CFO." in text


def test_companies_do_not_see_each_other(client, send):
    item = send("nordwerk", "clean")
    assert client.get("/api/brightdesk/invoices").json() == []
    assert client.get(f"/api/brightdesk/invoices/{item['id']}").status_code == 404
    assert client.get(f"/c/brightdesk/invoices/{item['id']}/file").status_code == 404
    for name in ("_template", "..", "nope"):
        assert client.get(f"/api/{name}/invoices").status_code == 404


def test_other_websites_cannot_post(client, send):
    item = send("nordwerk", "clean")
    url = f"/api/nordwerk/invoices/{item['id']}/decision"
    form = {"action": "approve", "actor": "x", "role": "cfo"}
    assert client.post(url, data=form, headers={"origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/companies", headers={"host": "evil.example"}).status_code == 400


def test_pages_render_for_every_gold_case(client, send):
    for name in (
        "clean",
        "price_and_bank_fraud",
        "credit_note",
        "unknown_vendor",
        "boxes_of_100",
        "clean_e_invoice",
        "short_delivery",
    ):
        page = client.get(f"/c/nordwerk/invoices/{send('nordwerk', name)['id']}")
        assert page.status_code == 200
    broken = client.post("/api/nordwerk/invoices", files={"file": ("<b>x.pdf", b"nothing")}).json()
    page = client.get(f"/c/nordwerk/invoices/{broken['id']}")
    assert page.status_code == 200 and "<b>x.pdf" not in page.text
    assert client.get("/c/nordwerk").status_code == 200
    assert client.get("/c/nordwerk?show=done").status_code == 200
    for company in ("nordwerk", "brightdesk", "harborline"):
        assert client.get(f"/c/{company}/rules").status_code == 200


def test_form_shows_why_a_decision_was_refused(client, send):
    item = send("nordwerk", "price_too_high")
    page = client.post(
        f"/c/nordwerk/invoices/{item['id']}",
        data={"action": "approve", "actor": "A. Reviewer", "role": "cfo"},
    )
    assert page.status_code == 400 and "Explain why" in page.text and "A. Reviewer" in page.text


def test_audit_trail_shows_tampering(client, send, tmp_path):
    decide(client, send("nordwerk", "clean"))
    store = Store(tmp_path)
    assert store.verify_audit_trail() is None
    db = sqlite3.connect(tmp_path / "apmatch.db")
    db.execute("UPDATE events SET actor='Someone Else' WHERE action='approved'")
    db.commit()
    db.close()
    assert store.verify_audit_trail() == 2
