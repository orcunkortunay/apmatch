from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))

from apmatch.config import load_profile  # noqa: E402
from apmatch.pipeline import Pipeline  # noqa: E402

COMPANIES = ROOT / "companies"
EVALS = ROOT / "evals"
TODAY = date(2026, 12, 15)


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
