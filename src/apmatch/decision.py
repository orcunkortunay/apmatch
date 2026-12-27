"""Turn findings into a recommendation. It never pays: even 'approve' waits for a person."""

from __future__ import annotations

from decimal import Decimal

from .checks import base_amount
from .config import CompanyProfile
from .models import Decision, Finding, Invoice, Outcome, Severity


def approver_for(profile: CompanyProfile, amount: Decimal | None) -> str:
    levels = profile.approval.levels
    if amount is None:
        return levels[-1].role  # unknown amount: ask the most senior role
    return next(level.role for level in levels if level.up_to is None or amount <= level.up_to)


def decide(profile: CompanyProfile, invoice: Invoice | None, findings: list[Finding]) -> Decision:
    amount = base_amount(profile, invoice) if invoice else None
    role = approver_for(profile, amount)
    serious = [f for f in findings if f.severity is not Severity.INFO]
    serious.sort(key=lambda f: (f.severity is not Severity.BLOCK, -abs(f.impact or 0)))
    if not serious:
        return Decision(
            outcome=Outcome.APPROVE,
            reasons=["All checks passed."],
            approver_role=role,
            assigned_to=role,
            amount_base_currency=amount,
        )
    blocked = serious[0].severity is Severity.BLOCK
    return Decision(
        outcome=Outcome.REJECT if blocked else Outcome.REVIEW,
        reasons=[f.message for f in serious],
        approver_role=role,
        assigned_to=serious[0].owner,
        amount_base_currency=amount,
    )
