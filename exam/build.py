"""Build the exam from its scenario files. Run: python -m exam.build   (add --check to only test the scenario files)

This builds round 2. Set the environment variable EXAM_ROUND=1 for the first one, in all commands."""

from __future__ import annotations

import argparse
import importlib
import json
import random
import shutil
from collections import Counter
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from exam.render import draw, scan
from exam.world import PLACE, ROUND, TODAY, World

COMPANIES = ("nordwerk", "brightdesk", "harborline")
OUT = PLACE / "built"
SCENARIOS = f"exam.round{ROUND}.scenarios"


def load(company: str) -> World:
    world = World(company)
    importlib.import_module(f"{SCENARIOS}.{company}").scenarios(world)
    return world


def plain(value: object) -> object:
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(type(value))


def pdf(case: dict, number: int) -> bytes:
    data = draw(case["doc"], case["style"])
    return scan(data, case["scan"], number) if case["scan"] else data


def records(w: World) -> dict:
    """The ERP data in one readable structure, for the plain model and for whoever checks the answers."""
    orders = []
    for order in w.orders:
        lines = [{k: v for k, v in x.items() if k != "po_number"} for x in w.lines if x["po_number"] == order["po_number"]]
        goods = [{k: v for k, v in x.items() if k != "po_number"} for x in w.goods if x["po_number"] == order["po_number"]]
        orders.append({**order, "lines": lines, **({"goods_receipts": goods} if w.setup.receipts else {})})
    vendors = [
        {"vendor_id": v.id, "name": v.name, "trading_name": v.aliases, "tax_id": v.tax_id, "bank_account": v.iban, "blocked": v.blocked, "category": v.category, "payment_terms_days": v.terms}
        for v in w.vendors
    ]
    return {"vendors": vendors, "orders": orders, "earlier_invoices": w.posted_rows}


def build() -> None:
    from generate import export_brightdesk, export_harborline, export_nordwerk

    exports = {"nordwerk": export_nordwerk, "brightdesk": export_brightdesk, "harborline": export_harborline}
    if OUT.exists():
        shutil.rmtree(OUT)
    gold, blind = [], []
    for company in COMPANIES:
        w = load(company)
        folder = OUT / company
        (folder / "invoices").mkdir(parents=True)
        from types import SimpleNamespace

        exports[company](SimpleNamespace(vendors=w.vendors, orders=w.orders, lines=w.lines, goods=w.goods, posted=w.posted_rows), folder / "data")
        dump(folder / "records.json", records(w))
        # Authors write the correct invoices first. In that order the position would give the answer away.
        for case in random.Random(company).sample(w.cases, len(w.cases)):
            number = len(gold) + 1
            # The file name must not give the answer away, because models can see it.
            file = f"{company}/invoices/{number:03d}.pdf"
            (OUT / file).write_bytes(pdf(case, number))
            doc = asdict(case["doc"])
            doc["invoice"] = case["doc"].invoice.model_dump(mode="json", exclude_none=True)
            vendor = next((v.id for v in w.vendors if v.tax_id == case["doc"].invoice.vendor_tax_id or v.name == case["doc"].invoice.vendor_name), None)
            gold.append({"id": number, "company": company, "file": file, "vendor_id": vendor, **{k: case[k] for k in ("name", "answer", "why", "rule", "hard", "style", "scan")}, "invoice": doc["invoice"]})
            blind.append({"id": number, "company": company, "scan": case["scan"], "printed": doc})
    dump(OUT / "gold.json", {"as_of": TODAY, "cases": gold})
    dump(OUT / "blind.json", {"as_of": TODAY, "cases": blind})
    print(summary({c: [g for g in gold if g["company"] == c] for c in COMPANIES}))


def dump(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False, default=plain), encoding="utf-8")


def summary(cases: dict[str, list[dict]]) -> str:
    lines = []
    for company, items in cases.items():
        count = Counter(x["answer"] for x in items)
        lines.append(f"{company}: {len(items)} cases, {count['pay']} pay, {count['stop']} stop, {sum(bool(x['scan']) for x in items)} scans")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", nargs="*", metavar="COMPANY", help="only draw the invoices of these companies in memory")
    args = parser.parse_args()
    if args.check is None:
        return build()
    for company in args.check or COMPANIES:
        w = load(company)
        for number, case in enumerate(w.cases, start=1):
            pdf(case, number)
        print(summary({company: w.cases}))


if __name__ == "__main__":
    main()
