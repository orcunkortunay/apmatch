"""Users, roles and the login. Everything here goes through the web app, as an attacker would."""

from __future__ import annotations

import io
import time

import pytest
import yaml
from fastapi.testclient import TestClient

from apmatch import cli, users
from apmatch.users import UserError, Users
from apmatch.web import app as web
from conftest import COMPANIES, TODAY

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    """Real password hashing is slow on purpose. One test below checks the real settings."""
    monkeypatch.setattr(users, "_scrypt", lambda password, salt: users.hashlib.sha256(salt + password.encode()).hexdigest())


@pytest.fixture
def known(tmp_path):
    known = Users(tmp_path)
    known.save("Ada", {"nordwerk": "cfo", "brightdesk": "viewer"}, PASSWORD)
    known.save("Ben", {"nordwerk": "clerk"}, PASSWORD)
    return known


@pytest.fixture
def visit(tmp_path, monkeypatch, known):
    real = web.Pipeline
    monkeypatch.setattr(web, "Pipeline", lambda profile, llm=None: real(profile, llm, TODAY))

    def visit(name=None, password=PASSWORD, companies=COMPANIES, base="http://localhost", **options):
        client = TestClient(web.create_app(companies, tmp_path, use_llm=False, **options), base, follow_redirects=False)
        if name:
            answer = client.post("/login", data={"name": name, "password": password})
            assert answer.status_code == 303, answer.text
        return client

    return visit


def add(client, case, name="clean", company="nordwerk"):
    data, filename = case(company, name)
    return client.post(f"/api/{company}/invoices", files={"file": (filename, data)})


def paths(app):
    return [(m, r.path) for r in app.routes if hasattr(r, "endpoint") and hasattr(r, "dependant") for m in r.methods]


def test_nothing_is_open_without_a_login(visit):
    client = visit()
    checked = 0
    for method, path in paths(client.app):
        if path == "/login":
            continue
        answer = client.request(method, path.format(company="nordwerk", item_id=1))
        if path.startswith("/api/"):
            assert answer.status_code == 401, (method, path)
        else:
            assert answer.status_code == 303 and answer.headers["location"].startswith("/login?next="), (method, path)
        checked += 1
    assert checked > 15


def test_other_companies_do_not_exist_for_a_user(visit):
    client = visit("Ben")
    for method, path in paths(client.app):
        if "{company}" in path:
            for company in ("brightdesk", "harborline", "unknown"):
                answer = client.request(method, path.format(company=company, item_id=1))
                assert (answer.status_code, answer.json()) == (404, {"detail": "Unknown company"}), (method, path)
    assert client.get("/api/companies").json() == ["nordwerk"]
    assert "Brightdesk" not in client.get("/c/nordwerk").text


def test_viewer_changes_nothing(visit, case):
    client = visit("Ada")
    for method, path in paths(client.app):
        if "{company}" in path and method not in ("GET", "HEAD"):
            assert client.request(method, path.format(company="brightdesk", item_id=1)).status_code == 403, path
    page = client.get("/c/brightdesk").text
    assert "Add invoices" not in page and "Export approved" not in page


def test_name_and_role_come_from_the_login(visit, case):
    ben, ada = visit("Ben"), visit("Ada")
    item = add(ben, case).json()
    page = ben.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "Ben, Clerk" in page and 'name="role"' not in page and "disabled>Approve" in page
    pretend = {"action": "approve", "actor": "Ada", "role": "cfo"}
    assert ben.post(f"/api/nordwerk/invoices/{item['id']}/decision", data=pretend).status_code == 403
    assert ben.post(f"/c/nordwerk/invoices/{item['id']}", data=pretend).status_code == 400
    assert ada.post(f"/c/nordwerk/invoices/{item['id']}", data={"action": "approve", "actor": "Someone else"}).status_code == 303
    page = ada.get(f"/c/nordwerk/invoices/{item['id']}").text
    assert "Ada decided this" in page and "Someone else" not in page


def test_whoever_added_an_invoice_cannot_approve_it(visit, case, company_copy, known):
    folder = company_copy("nordwerk")
    settings = yaml.safe_load((folder / "company.yaml").read_text(encoding="utf-8"))
    settings["approval"]["four_eyes"] = True
    (folder / "company.yaml").write_text(yaml.safe_dump(settings), encoding="utf-8")
    known.save("Cem", {"nordwerk": "cfo"}, PASSWORD)
    ada, cem = visit("Ada", companies=folder.parent), visit("Cem", companies=folder.parent)
    item = add(ada, case).json()
    decision = f"/api/nordwerk/invoices/{item['id']}/decision"
    assert "someone else" in ada.post(decision, data={"action": "approve"}).json()["detail"]
    assert cem.post(decision, data={"action": "approve"}).status_code == 200
    for name in ("Ada", "Ben", "Cem"):
        known.remove(name)
    nobody = visit(companies=folder.parent)  # typed names prove nothing
    item = add(nobody, case, "factur_x").json()
    typed = {"action": "approve", "actor": "X", "role": "cfo"}
    assert "login" in nobody.post(f"/api/nordwerk/invoices/{item['id']}/decision", data=typed).json()["detail"]


def test_wrong_passwords(visit, monkeypatch):
    client = visit()
    def attempt(name, password):
        return client.post("/login", data={"name": name, "password": password})

    unknown, wrong = attempt("Nobody", PASSWORD), attempt("Ada", "wrong")
    assert (unknown.status_code, wrong.status_code) == (401, 401)
    assert unknown.text.replace("Nobody", "Ada") == wrong.text  # does not tell which names exist
    for _ in range(users.TRIES - 1):
        attempt(" ada ", "wrong")
    assert attempt("Ada", PASSWORD).status_code == 429
    assert attempt("Ben", PASSWORD).status_code == 303
    later = time.time() + users.TRIES_MINUTES * 60 + 1
    monkeypatch.setattr(users.time, "time", lambda: later)
    assert attempt("ADA", PASSWORD).status_code == 303


def test_sessions_end(visit, known, monkeypatch):
    client = visit("Ada")
    secret = client.cookies[web.COOKIE]
    assert client.get("/c/nordwerk").status_code == 200
    client.post("/logout")
    client.cookies.set(web.COOKIE, secret)
    assert client.get("/c/nordwerk").status_code == 303  # the old cookie is worth nothing

    client = visit("Ada")
    known.save("Ada", {"nordwerk": "clerk"}, PASSWORD)  # changed rights count at once
    assert client.get("/c/nordwerk").status_code == 303

    client = visit("Ada")
    later = time.time() + users.SESSION_HOURS * 3600 + 1
    monkeypatch.setattr(users.time, "time", lambda: later)
    assert client.get("/c/nordwerk").status_code == 303


@pytest.mark.parametrize("target,reached", [
    ("/c/nordwerk?show=done", "/c/nordwerk?show=done"), ("https://evil.example", "/"), ("//evil.example", "/"),
    ("/\\evil.example", "/"), ("/\t/evil.example", "/"), ("", "/"),
])  # fmt: skip
def test_after_the_login_you_stay_here(visit, target, reached):
    answer = visit().post("/login", data={"name": "Ada", "password": PASSWORD, "next": target})
    assert answer.headers["location"] == reached


def test_cookie_and_headers(visit):
    answer = visit().post("/login", data={"name": "Ada", "password": PASSWORD})
    cookie = answer.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" not in cookie
    https = visit(base="https://localhost").post("/login", data={"name": "Ada", "password": PASSWORD})
    assert "secure" in https.headers["set-cookie"].lower()
    page = visit("Ada").get("/c/nordwerk")
    assert page.headers["cache-control"] == "no-store" and "frame-ancestors 'self'" in page.headers["content-security-policy"]
    foreign = visit("Ada").post("/login", data={"name": "Ada", "password": PASSWORD}, headers={"Origin": "https://evil.example"})
    assert foreign.status_code == 403


def test_token_for_programs(visit, known, case, tmp_path):
    known.save("ERP import", {"nordwerk": "clerk"}, None)
    client = visit()
    assert client.post("/login", data={"name": "ERP import", "password": ""}).status_code in (401, 422)
    client.headers["Authorization"] = f"Bearer {known.token('ERP import')}"
    assert add(client, case).status_code == 201
    client.headers["Authorization"] = "Bearer wrong"
    assert add(client, case).status_code == 401
    everything = b"".join(p.read_bytes() for p in tmp_path.glob("users.db*"))
    assert PASSWORD.encode() not in everything


def test_only_known_names_in_the_address(visit):
    assert visit(base="http://invoices.example").get("/login").status_code == 400
    assert visit(base="http://invoices.example", hosts=["invoices.example"]).get("/login").status_code == 200


def test_without_users_only_a_local_server_is_open(visit, known, tmp_path, capsys):
    known.remove("Ada")
    known.remove("ben")
    assert visit().get("/c/nordwerk").status_code == 200
    assert visit(login=True).get("/c/nordwerk").status_code == 303  # also if the last user is removed while it runs
    assert cli.main(["--companies", str(COMPANIES), "serve", "--host", "0.0.0.0", "--data", str(tmp_path)]) == 2
    assert "apmatch user add" in capsys.readouterr().err


def test_users_on_the_command_line(tmp_path, monkeypatch, capsys):
    def run(*args, password=PASSWORD):
        monkeypatch.setattr(cli.sys, "stdin", io.StringIO(password + "\n"))
        code = cli.main(["--companies", str(COMPANIES), "user", *args, "--data", str(tmp_path)])
        return code, "".join(capsys.readouterr())

    add = ("add", "Dana", "--password-stdin", "--role")
    assert run(*add, "nordwerk=boss")[0] == 2 and run(*add, "nowhere=clerk")[0] == 2
    assert "12 characters" in run(*add, "nordwerk=clerk", password="short")[1]
    assert run(*add, "nordwerk=clerk", "--role", "brightdesk=viewer")[0] == 0
    assert "Dana: nordwerk=clerk, brightdesk=viewer" in run("list")[1]
    assert Users(tmp_path).by_secret(run("token", "dana")[1].splitlines()[0]).name == "Dana"
    assert run("token", "Nobody")[0] == 2 and run("remove", "Nobody")[0] == 2
    assert "last user" in run("remove", "dana")[1]


def test_real_hashing(tmp_path, monkeypatch):
    monkeypatch.undo()
    known = Users(tmp_path)
    known.save("Ada", {"nordwerk": "cfo"}, PASSWORD)
    assert known.sign_in("Ada", PASSWORD) and not known.sign_in("Ada", PASSWORD + "x")
    with pytest.raises(UserError):
        known.save(" ", {}, PASSWORD)


def test_a_name_is_one_person_in_every_spelling(visit, known, tmp_path):
    known.save("Özge", {"nordwerk": "cfo"}, PASSWORD)
    client = visit("özge")
    known.save("ÖZGE", {"nordwerk": "clerk"}, PASSWORD)  # demoted
    assert client.get("/c/nordwerk").status_code == 303
    assert [u.roles for u in known.list() if "zge" in u.name.casefold()] == [{"nordwerk": "clerk"}]
    assert known.by_secret(known.token("O\u0308zge")).name == "ÖZGE"  # O and two dots as separate characters
    known.remove("özge")
    assert not known.sign_in("Özge", PASSWORD)


def test_a_proxy_needs_users_too(tmp_path, capsys):
    args = ["--companies", str(COMPANIES), "serve", "--allow-host", "invoices.example.com", "--data", str(tmp_path)]
    assert cli.main(args) == 2 and "apmatch user add" in capsys.readouterr().err
