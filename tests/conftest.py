from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))

from apmatch import users  # noqa: E402
from apmatch.config import load_profile  # noqa: E402
from apmatch.pipeline import Pipeline  # noqa: E402
from apmatch.users import Users  # noqa: E402
from apmatch.web import app as web  # noqa: E402

COMPANIES = ROOT / "companies"
EVALS = ROOT / "evals"
TODAY = date(2026, 12, 15)
PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def no_real_credentials(monkeypatch, tmp_path):
    """Tests must never reach the paid API, even on a machine that is signed in."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "no-credentials"))


@pytest.fixture
def pipeline():
    return lambda company, llm=None: Pipeline(load_profile(COMPANIES / company), llm, TODAY)


@pytest.fixture
def case():
    def read(company: str, name: str) -> tuple[bytes, str]:
        path = next((EVALS / company).glob(f"*_{name}.*"))
        return path.read_bytes(), path.name

    return read


@pytest.fixture
def company_copy(tmp_path):
    """A company folder that a test may change."""

    def copy(company: str) -> Path:
        target = tmp_path / "companies" / company
        shutil.copytree(COMPANIES / company, target)
        return target

    return copy


@pytest.fixture
def client(tmp_path, monkeypatch):
    real = web.Pipeline
    monkeypatch.setattr(web, "Pipeline", lambda profile, llm=None: real(profile, llm, TODAY))
    return TestClient(web.create_app(COMPANIES, tmp_path, use_llm=False), "http://localhost", follow_redirects=False)


@pytest.fixture
def send(client, case):
    def upload(company, name):
        data, filename = case(company, name)
        response = client.post(f"/api/{company}/invoices", files={"file": (filename, data)})
        assert response.status_code in (200, 201), response.text
        return response.json()

    return upload


@pytest.fixture
def fast(monkeypatch):
    """Real password hashing is slow on purpose. One test in test_login.py checks the real settings."""
    monkeypatch.setattr(users, "_scrypt", lambda password, salt: users.hashlib.sha256(salt + password.encode()).hexdigest())


@pytest.fixture
def known(tmp_path, fast):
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
