from __future__ import annotations

import csv
import io
import re
import sqlite3
from datetime import timedelta
from decimal import Decimal

from render import cii

from apmatch.config import Prices
from apmatch.figures import figures
from apmatch.store import Store
from apmatch.web import app as web
from conftest import COMPANIES, TODAY
from test_rules import gold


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


def test_the_wrong_number_is_marked(client, send):
    for name, column in (("price_too_high", "206.08"), ("short_delivery", "90")):
        page = client.get(f"/c/nordwerk/invoices/{send('nordwerk', name)['id']}").text
        assert [re.sub(r"<.*", "", x) for x in re.findall(r'class="num wrong">([^\n]*)', page)] == [column], name


def test_list_is_grouped_by_urgency(client, send):
    for name in ("clean", "price_too_high", "bank_account_changed"):
        send("nordwerk", name)
    page = client.get("/c/nordwerk").text
    groups = re.findall(r'scope="rowgroup">([^<]+)', page)
    assert groups == ["Do not pay", "Check first", "Ready to approve"]
    assert "Export approved" not in page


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


def test_figures(client, send):
    assert "once invoices were added" in client.get("/c/nordwerk/figures").text
    clean, price, bank = (send("nordwerk", name) for name in ("clean", "price_too_high", "bank_account_changed"))
    decide(client, clean, "return", comment="Wrong department")  # no check had found anything
    decide(client, price, comment="Agreed on the phone")  # paid although a check found something
    decide(client, bank, "reject", comment="Fraud")
    send("nordwerk", "factur_x")
    text = re.sub(r"<[^>]+>|\s+", " ", client.get("/c/nordwerk/figures").text)
    text = " ".join(text.split())
    assert "4 invoices checked, 3 decided, 1 waiting" in text
    assert "Decided as recommended 1 of 3" in text
    assert "Time to decide under 1 day" in text
    assert "Approved although the program stopped it 1" in text
    assert "Stopped although the program recommended approval 1" in text
    assert "line.price 1 1 1 (100%)" in text and "vendor.bank_mismatch 1 1 0" in text
    held = Decimal(bank["result"]["decision"]["amount_base_currency"])
    assert f"Held back {held:,.2f} EUR" in text
    assert "AI, per invoice" not in text  # none was used


def test_figures_show_what_the_model_costs(client, send, tmp_path):
    item = send("nordwerk", "clean")
    store, profile = Store(tmp_path), web.load_profile(COMPANIES / "nordwerk")
    known = store.get("nordwerk", item["id"])
    for tokens in (4000, 6000):  # checked a second time: both runs were paid
        result = known.result.model_copy(update={"usage": {"requests": 1, "input_tokens": tokens, "output_tokens": 500}})
        known = store.update_result(known, result)
    assert known.result.usage == {"requests": 2, "input_tokens": 10000, "output_tokens": 1000}
    assert figures(store, profile).cost is None
    profile.llm.prices = Prices(input=Decimal(4), output=Decimal(20))
    seen = figures(store, profile)
    assert (seen.with_ai, seen.tokens, seen.cost_each) == (1, 11000, Decimal("0.06"))


def test_discount_and_booking_reach_the_screen_and_the_export(client, send):
    item = send("nordwerk", "e_invoice_cii")
    page = client.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "2% less" in page
    decide(client, item)
    power = send("brightdesk", "electricity_without_order")
    assert "Usually booked to account 7200, cost centre 2100 (4 of the last 4)" in client.get(f"/c/brightdesk/invoices/{power['id']}").text
    row = next(csv.DictReader(io.StringIO(client.get("/api/nordwerk/approved.csv").text)))
    gross = Decimal(row["gross"])
    assert (row["discount_percent"], row["discount_amount"]) == ("2", str((gross * 2 / 100).quantize(Decimal("0.01"))))
    assert row["suggested_account"] == ""


def test_credit_note_makes_room_only_after_approval(client):
    """Ordered 50, invoiced 40. Goods for the last 10 are invoiced, returned, credited and delivered again."""

    def upload(number, doc_type="invoice", **changes):
        inv = gold("nordwerk", "replacement_after_credit").model_copy(update={"invoice_number": number, "doc_type": doc_type, **changes})
        return client.post("/api/nordwerk/invoices", files={"file": ("x.xml", cii(inv, []))}).json()

    def again(item):
        return codes(client.post(f"/api/nordwerk/invoices/{item['id']}/check").json())

    decide(client, upload("A-1"))
    credit = upload("C-1", "credit_note", referenced_invoice="A-1", due_date=None)
    assert codes(credit) == []
    second = upload("A-2", invoice_date=TODAY - timedelta(days=2), due_date=None)
    assert "line.over_ordered" in codes(second)
    assert "line.over_ordered" in again(second)
    decide(client, credit)
    assert "line.over_ordered" not in again(second)


def test_negative_invoice_makes_no_room_before_approval(client):
    def upload(number, sign=1, **changes):
        inv = gold("nordwerk", "clean").model_copy(update={"invoice_number": number, "due_date": None, **changes})
        inv.lines[0].quantity *= sign
        for name in ("net_total", "tax_total", "gross_total"):
            setattr(inv, name, getattr(inv, name) * sign)
        inv.lines[0].line_total *= sign
        return client.post("/api/nordwerk/invoices", files={"file": ("x.xml", cii(inv, []))}).json()

    decide(client, upload("A-1"))
    back = upload("A-2", -1, referenced_invoice="A-1")
    assert back["result"]["document"]["invoice"]["doc_type"] == "credit_note"
    again = upload("A-3", invoice_date=TODAY - timedelta(days=1))
    assert "line.over_ordered" in codes(again)
    decide(client, back)
    assert "line.over_ordered" not in codes(client.post(f"/api/nordwerk/invoices/{again['id']}/check").json())


def test_unreadable_but_approved_is_in_the_export(client):
    item = client.post("/api/nordwerk/invoices", files={"file": ("=broken.xml", b"<Invoice><broken>")}).json()
    assert decide(client, item, comment="Typed in by hand").status_code == 200
    row = next(csv.DictReader(io.StringIO(client.post("/api/nordwerk/export").text)))
    assert row["file"] == "'=broken.xml" and row["gross"] == "" and None not in row


def test_the_same_invoice_under_two_vendor_numbers_is_approved_once(client, send, tmp_path):
    first = send("brightdesk", "electricity_without_order")
    store = Store(tmp_path)
    known = store.get("brightdesk", first["id"])
    copy = known.result.model_copy(update={"vendor_id": "SUP-041", "same_vendor": ["SUP-104"], "sha256": "0" * 64})
    second = store.add(b"copy", copy)
    assert decide(client, first, company="brightdesk", comment="ok").status_code == 200
    refused = client.post(f"/api/brightdesk/invoices/{second.id}/decision", data={"action": "approve", "actor": "B", "role": "cfo", "comment": "ok"})
    assert refused.status_code == 403 and "already approved" in refused.json()["detail"]
