"""Checks that only Harborline needs. Settings cover most wishes; this file is for the rest."""

from apmatch.checks import Context, Spec
from apmatch.models import Severity

CODE = "fresh.invoiced_before_delivery"
SPEC = Spec(
    severity=Severity.REVIEW,
    owner="category_buyer",
    title="Fresh goods invoiced before delivery",
    policy_query="fresh goods invoiced before delivery weight",
)


def invoiced_before_delivery(ctx: Context) -> None:
    """Fresh goods are weighed on arrival, so an earlier invoice can only contain an estimated weight."""
    if ctx.vendor is None or ctx.vendor.category != "fresh" or ctx.invoice.invoice_date is None:
        return
    for number, receipts in ctx.receipts.items():
        arrived = [r.received_on for r in receipts if r.received_on]
        if arrived and ctx.invoice.invoice_date < min(arrived):
            ctx.add(
                CODE,
                f"Invoiced on {ctx.invoice.invoice_date}, but {number} was delivered on {min(arrived)}.",
                expected=f"on or after {min(arrived)}",
                actual=str(ctx.invoice.invoice_date),
            )


def register(pipeline) -> None:
    pipeline.add_check(CODE, SPEC, invoiced_before_delivery)
