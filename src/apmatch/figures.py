"""What the program did so far, and how often people disagreed with it.

Two numbers matter most. Invoices that were recommended for payment and then stopped by a person show what the program
misses. Checks that people overrule again and again are too strict, or their limits are wrong.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from statistics import median

from .config import CompanyProfile
from .models import ZERO, Outcome, Severity
from .store import UNDECIDED, Store


@dataclass
class CheckRow:
    code: str
    title: str
    found: int = 0
    decided: int = 0
    overruled: int = 0  # approved although this check had found something


@dataclass
class Figures:
    total: int = 0
    waiting: int = 0
    recommended: Counter = field(default_factory=Counter)  # outcome -> invoices
    followed: int = 0
    paid_anyway: int = 0  # stopped by the program, approved by a person
    missed: int = 0  # recommended for payment, stopped by a person
    held_back: Decimal = ZERO  # in the company's currency, stopped by both
    days_to_decide: float | None = None
    checks: list[CheckRow] = field(default_factory=list)
    with_ai: int = 0
    tokens: int = 0
    cost: Decimal | None = None  # USD

    @property
    def decided(self) -> int:
        return self.total - self.waiting

    @property
    def cost_each(self) -> Decimal | None:
        return self.cost / self.with_ai if self.cost is not None and self.with_ai else None


def figures(store: Store, profile: CompanyProfile) -> Figures:
    result, checks, waits = Figures(), {}, []
    decided_at = store.decided_at(profile.company.id)
    read = written = 0
    for item in store.list(profile.company.id):
        decision, open_ = item.result.decision, item.status in UNDECIDED
        approved, recommended = item.status == "approved", decision.outcome is Outcome.APPROVE
        result.total += 1
        result.recommended[decision.outcome.value] += 1
        for finding in {f.code: f for f in item.result.findings if f.severity is not Severity.INFO}.values():
            row = checks.setdefault(finding.code, CheckRow(finding.code, finding.title))
            row.found += 1
            row.decided += not open_
            row.overruled += approved
        if item.result.usage:
            result.with_ai += 1
            read += item.result.usage.get("input_tokens", 0)
            written += item.result.usage.get("output_tokens", 0)
        if open_:
            result.waiting += 1
            continue
        waits.append(datetime.fromisoformat(decided_at[item.id]) - datetime.fromisoformat(item.created_at))
        result.followed += approved == recommended
        result.paid_anyway += approved and not recommended
        result.missed += recommended and not approved
        if not approved and not recommended:
            result.held_back += decision.amount_base_currency or ZERO
    result.checks = sorted(checks.values(), key=lambda row: (-row.found, row.title))
    result.days_to_decide = median(w.total_seconds() for w in waits) / 86400 if waits else None
    result.tokens = read + written
    if profile.llm.prices and result.with_ai:
        result.cost = (read * profile.llm.prices.input + written * profile.llm.prices.output) / 1_000_000
    return result
