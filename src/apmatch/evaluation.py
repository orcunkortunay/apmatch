"""Compare the pipeline with the expected results.

The most expensive mistake is recommending approval for an invoice that has a problem, so false approvals are
reported on their own and not hidden inside an accuracy figure.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import Outcome, Result, Severity
from .normalize import compact
from .pipeline import Pipeline

HEADER_FIELDS = ("doc_type", "invoice_number", "invoice_date", "due_date", "vendor_name", "vendor_tax_id", "vendor_iban",
                 "buyer_name", "po_numbers", "referenced_invoice", "currency", "net_total", "tax_total", "gross_total")  # fmt: skip
LINE_FIELDS = ("description", "sku", "quantity", "unit", "unit_price", "line_total", "tax_rate")


def _same(expected: Any, actual: Any) -> bool:
    if expected in (None, "", []) or actual in (None, "", []):
        return expected in (None, "", []) and actual in (None, "", [])
    if isinstance(expected, list):
        return [compact(x) for x in expected] == [compact(x) for x in actual]
    if isinstance(actual, Decimal):
        return Decimal(str(expected)) == actual
    return compact(str(expected)) == compact(str(actual))


def _reading_errors(expected: dict[str, Any], result: Result) -> tuple[int, list[str]]:
    """Number of compared fields, and the ones that were read wrongly."""
    lines = expected["lines"]
    count = len(HEADER_FIELDS) + len(lines) * len(LINE_FIELDS)
    if result.document is None:
        return count, ["document unreadable"] * count
    invoice = result.document.invoice
    errors = [
        f"{name}: expected {expected.get(name)!r}, read {str(getattr(invoice, name))!r}"
        for name in HEADER_FIELDS
        if not _same(expected.get(name), getattr(invoice, name))
    ]
    if len(invoice.lines) != len(lines):
        errors += [f"expected {len(lines)} lines, read {len(invoice.lines)}"] * (
            len(lines) * len(LINE_FIELDS)
        )
        return count, errors
    for wanted, line in zip(lines, invoice.lines, strict=True):
        for name in LINE_FIELDS:
            left, right = wanted.get(name), getattr(line, name)
            if name == "unit" and result.document.method in ("ubl", "cii", "hybrid"):
                continue  # e-invoices carry UN/ECE codes instead of the printed unit
            if not _same(left, right):
                errors.append(f"line {line.line_no} {name}: expected {left!r}, read {str(right)!r}")
    return count, errors


def evaluate(gold_folder: Path, companies: Path, use_llm: bool = False, workers: int = 4) -> dict[str, Any]:
    gold = json.loads((gold_folder / "gold.json").read_text(encoding="utf-8"))
    pipeline = Pipeline.for_company(companies / gold["company"], use_llm, date.fromisoformat(gold["as_of"]))

    def run(case: dict[str, Any]) -> dict[str, Any]:
        # Each case is judged on its own: no queue is passed in, so cases cannot influence each other.
        result = pipeline.process((gold_folder / case["file"]).read_bytes(), case["file"])
        found = {f.code for f in result.findings if f.severity is not Severity.INFO}
        info = {f.code for f in result.findings if f.severity is Severity.INFO}
        compared, wrong = _reading_errors(case["invoice"], result)
        return {
            "file": case["file"], "about": case["about"],
            "expected": case["outcome"], "actual": result.decision.outcome.value,
            "missed": sorted(set(case["findings"]) - found), "extra": sorted(found - set(case["findings"])),
            "expected_findings": case["findings"], "info_ok": info == set(case["info"]),
            "info_found": sorted(info), "fields": compared, "wrong_fields": wrong,
            "agent": result.investigation.author if result.investigation else None,
            "agent_error": result.investigation.error if result.investigation else None,
        }  # fmt: skip

    with ThreadPoolExecutor(max_workers=workers if pipeline.llm else 1) as pool:
        rows = list(pool.map(run, gold["cases"]))
    return {
        "company": gold["company"],
        "reader": "llm" if pipeline.llm else "offline",
        "model": pipeline.profile.llm.model if pipeline.llm else None,
        "summary": summarize(rows),
        "cases": rows,
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    approve = Outcome.APPROVE.value
    hits = sum(len(r["expected_findings"]) - len(r["missed"]) for r in rows)
    missed, extra = sum(len(r["missed"]) for r in rows), sum(len(r["extra"]) for r in rows)
    fields = sum(r["fields"] for r in rows)
    problems = [r for r in rows if r["expected"] != approve]
    clean = [r for r in rows if r["expected"] == approve]
    return {
        "cases": len(rows),
        "outcome_correct": sum(r["expected"] == r["actual"] for r in rows),
        "false_approvals": sum(r["actual"] == approve for r in problems),
        "problem_cases": len(problems),
        "needless_stops": sum(r["actual"] != approve for r in clean),
        "clean_cases": len(clean),
        "finding_recall": round(hits / (hits + missed), 4) if hits + missed else 1.0,
        "finding_precision": round(hits / (hits + extra), 4) if hits + extra else 1.0,
        "field_accuracy": round(1 - sum(len(r["wrong_fields"]) for r in rows) / fields, 4) if fields else 1.0,
    }


def format_report(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"{report['company']} (reader: {report['reader']}{', ' + report['model'] if report['model'] else ''})",
        f"  Recommendation correct   {s['outcome_correct']}/{s['cases']}",
        f"  False approvals          {s['false_approvals']}/{s['problem_cases']} invoices with a problem",
        f"  False alarms             {s['needless_stops']}/{s['clean_cases']} clean invoices",
        f"  Findings                 recall {s['finding_recall']:.1%}, precision {s['finding_precision']:.1%}",
        f"  Fields read correctly    {s['field_accuracy']:.1%}",
    ]
    for r in report["cases"]:
        problems = []
        if r["expected"] != r["actual"]:
            problems.append(f"expected {r['expected']}, got {r['actual']}")
        problems += [f"missed {c}" for c in r["missed"]] + [f"extra {c}" for c in r["extra"]]
        if not r["info_ok"]:
            problems.append(f"notes were {r['info_found']}")
        problems += list(dict.fromkeys(r["wrong_fields"]))[:3]
        if r["agent_error"]:
            problems.append(f"agent: {r['agent_error']}")
        if problems:
            lines.append(f"  - {r['file']}: " + "; ".join(problems))
    return "\n".join(lines)
