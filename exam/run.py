"""Take the exam.

    python -m exam.run seal                          freeze program, invoices and answers before the first run
    python -m exam.run take apmatch --limit 10       the program          (costs money)
    python -m exam.run take plain --limit 7          the model on its own (costs money)
    python -m exam.run take apmatch-haiku --limit 2  the same with the small model, also: plain-haiku
    python -m exam.run pilot --limit 0.2             does the small model work at all? Three invoices of exam 2, no result
    python -m exam.run trial apmatch-haiku --limit 0.9    today's program on a finished exam. No result: it knows these invoices
    python -m exam.run report

A run continues where the last one stopped. Every answer is kept with the model's raw reply in the results folder of its round.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from math import comb, sqrt
from pathlib import Path
from typing import Any

import anthropic

from apmatch import __version__
from apmatch.config import CompanyProfile, LLMConfig, load_profile
from apmatch.evaluation import _reading_errors
from apmatch.llm import LLM, LLMError
from apmatch.models import Outcome, Severity
from apmatch.pipeline import Pipeline
from exam import plain
from exam.world import PLACE, ROOT

BUILT, RESULTS, SEAL = PLACE / "built", PLACE / "results", PLACE / "SEAL.json"
UNSURE = PLACE / "UNSURE.json"
LONG = 25  # lines. Long invoices are also reported on their own
# dollars per million tokens, input and output, checked on 27 December 2026
PRICES = {"claude-opus-5-6": (4, 20), "claude-haiku-5-5": (0.1, 0.5)}
LONG_PROMPT = {"claude-haiku-5-5": (100_000, (0.5, 2.5))}  # above this many input tokens, the second price applies
CANDIDATES = {
    "apmatch": ("apmatch", "claude-opus-5-6"), "plain": ("plain", "claude-opus-5-6"),
    "apmatch-haiku": ("apmatch", "claude-haiku-5-5"), "plain-haiku": ("plain", "claude-haiku-5-5"),
}  # fmt: skip
ATTEMPTS = 3  # A candidate that gives no usable answer this often has not cleared the invoice: it counts as "stop"


def digest(*places: Path) -> str:
    """One hash over all files. Line endings are ignored, because git may change them."""
    total = hashlib.sha256()
    for place in places:
        for path in sorted(place.rglob("*")) if place.is_dir() else [place]:
            if path.is_file() and not any(part == "__pycache__" or part.endswith(".egg-info") for part in path.parts):
                content = path.read_bytes()
                if path.suffix not in (".pdf", ".db"):
                    content = content.replace(b"\r\n", b"\n")
                total.update(path.relative_to(place.parent).as_posix().encode() + b"\0" + hashlib.sha256(content).digest())
    return total.hexdigest()


def fingerprint() -> dict[str, str]:
    extra = {"protocol": PLACE / "PROTOCOL.md", "unsure": UNSURE}  # since exam 3
    return {
        **{name: digest(path) for name, path in extra.items() if path.exists()},
        "program": digest(ROOT / "src", ROOT / "companies"),
        "exam": digest(BUILT, ROOT / "exam" / "FACTS.md"),
        "comparison": digest(ROOT / "exam" / "plain.py"),
    }


def seal() -> None:
    if any(RESULTS.glob("*.jsonl")):
        sys.exit("There are results already. Move the results folder away before sealing again.")
    value = {"sealed_at": datetime.now(UTC).isoformat(timespec="seconds"), **fingerprint()}
    SEAL.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(value, indent=1))


class Meter:
    """Counts what every request costs, whoever sends it."""

    def __init__(self) -> None:
        self.local, self.lock, self.spent = threading.local(), threading.Lock(), 0.0

    def start(self) -> None:
        self.local.replies = []

    def hook(self, response: Any) -> None:
        response.read()
        body = response.json()
        usage = body.get("usage") or {}
        rate = PRICES.get(body.get("model"), (10, 50))  # an unknown fallback model is counted at the highest price
        border, high = LONG_PROMPT.get(body.get("model"), (float("inf"), rate))
        rate = high if usage.get("input_tokens", 0) > border else rate
        cost = (usage.get("input_tokens", 0) * rate[0] + usage.get("output_tokens", 0) * rate[1]) / 1e6
        with self.lock:
            self.spent += cost
        self.local.replies.append({"cost": cost, "model": body.get("model"), "usage": usage, "stop_reason": body.get("stop_reason"),
                                   "content": body.get("content"), "error": body.get("error")})  # fmt: skip


def client(meter: Meter) -> anthropic.Anthropic:
    http = anthropic.DefaultHttpxClient(timeout=600, event_hooks={"response": [meter.hook]})
    return anthropic.Anthropic(timeout=600, max_retries=3, http_client=http)


def company(name: str, built: Path) -> CompanyProfile:
    """The company's settings of today with the ERP data of an exam."""
    profile = load_profile(ROOT / "companies" / name)
    profile.data.location = str((built / name / profile.data.location).resolve())  # keeps "data" or "data/wms.db"
    booked = profile.data.tables["posted_invoices"]
    if profile.data.connector == "csv":  # some columns came with version 4, so the files of older exams do not have them
        with (built / name / "data" / booked.source).open(encoding=profile.data.encoding) as file:
            header = file.readline().strip().split(profile.data.delimiter)
        booked.columns = {ours: theirs for ours, theirs in booked.columns.items() if theirs in header}
    return profile


def program(llm: LLM, as_of: str) -> dict[str, Pipeline]:
    """The real pipeline on the exam's ERP data. Explanations are off: they cannot change what is stopped."""
    pipelines = {}
    for folder in sorted(p for p in BUILT.iterdir() if p.is_dir()):
        profile = company(folder.name, BUILT)
        profile.llm.mode, profile.llm.investigate = "required", "never"  # no silent switch to the offline reader
        pipelines[folder.name] = Pipeline(profile, llm, date.fromisoformat(as_of))
    return pipelines


def check_seal() -> None:
    sealed = json.loads(SEAL.read_text(encoding="utf-8")) if SEAL.exists() else sys.exit("Run 'seal' first.")
    if changed := [k for k, v in fingerprint().items() if sealed.get(k) != v]:
        sys.exit(f"Changed since the exam was sealed: {', '.join(changed)}. The result would not count.")


def use_trial_folder() -> None:
    """A trial never touches the results of the exam. Its folder names the program, so that two programs are not mixed."""
    global RESULTS
    RESULTS = PLACE / f"trial_{__version__}"
    RESULTS.mkdir(exist_ok=True)
    stamp, value = RESULTS / "PROGRAM.json", {"program": fingerprint()["program"]}
    if not stamp.exists():
        stamp.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    elif json.loads(stamp.read_text(encoding="utf-8")) != value:
        sys.exit(f"The program has changed since this trial began. Move {RESULTS} away to begin another one.")


def read_trial(version: str) -> None:
    global RESULTS
    RESULTS = PLACE / f"trial_{version}"
    if not RESULTS.is_dir():
        sys.exit(f"There is no trial of version {version} in {PLACE}.")


def take(name: str, limit: float, effort: str, only: list[int] | None, workers: int, api: anthropic.Anthropic | None = None, meter: Meter | None = None) -> list[dict]:
    """Returns the new rows. Nothing starts once `limit` dollars are spent."""
    solver, model = CANDIDATES[name]
    gold = json.loads((BUILT / "gold.json").read_text(encoding="utf-8"))
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}.jsonl"
    done = {r["id"] for r in rows(name)}
    cases = [c for c in gold["cases"] if c["id"] not in done and (not only or c["id"] in only)]
    meter = meter or Meter()
    llm = LLM(LLMConfig(model=model), api or client(meter))
    pipelines = program(llm, gold["as_of"]) if solver == "apmatch" else {}
    records = {c: json.loads((BUILT / c / "records.json").read_text(encoding="utf-8")) for c in {x["company"] for x in cases}}

    def solve(case: dict) -> dict | None:
        if meter.spent >= limit:
            return None
        meter.start()
        started, pdf = time.time(), (BUILT / case["file"]).read_bytes()
        row: dict[str, Any] = {"id": case["id"], "solver": name}
        try:
            if solver == "apmatch":
                result = pipelines[case["company"]].process(pdf, "invoice.pdf")
                if result.document is None:
                    raise LLMError("; ".join(result.decision.reasons))
                if any(f.code == "second_check.unavailable" for f in result.findings):
                    raise LLMError(result.decision.reasons[0])  # a failed request is no answer
                findings = [f for f in result.findings if f.severity is not Severity.INFO]
                compared, wrong = _reading_errors(case["invoice"], result)
                row |= {"answer": "pay" if result.decision.outcome is Outcome.APPROVE else "stop", "reason": " | ".join(result.decision.reasons),
                        "outcome": result.decision.outcome.value, "codes": [f.code for f in findings], "asked_second": result.second_check is not None, "fields": compared, "wrong_fields": wrong}  # fmt: skip
            else:
                verdict = plain.solve(llm, case, pdf, records[case["company"]], gold["as_of"], effort)
                row |= {"answer": verdict.answer, "reason": verdict.reason, "effort": effort}
        except LLMError as exc:
            row["error"] = str(exc)
        replies = meter.local.replies
        row |= {"seconds": round(time.time() - started, 1), "cost": round(sum(r["cost"] for r in replies), 5), "replies": replies}
        with meter.lock, path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    with ThreadPoolExecutor(workers) as pool:
        new = [r for r in pool.map(solve, cases) if r]
    failed = [r for r in new if "error" in r]
    print(f"{name}: {len(new)} of {len(cases)} open cases done, ${meter.spent:.2f} spent, {len(failed)} failed")
    for r in failed:
        print(f"  {r['id']}: {r['error']}")
    if len(new) < len(cases):
        print("  Stopped at the cost limit. Run the command again to continue.")
    return new


def rows(solver: str) -> list[dict]:
    """Answers so far. A technical failure is not an answer: the case is asked again."""
    path = RESULTS / f"{solver}.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    good, tries = [], {}
    for r in map(json.loads, lines):
        if "error" not in r:
            good.append(r)
        elif re.search("no usable answer|did not match the expected format|the answer was empty", r["error"]):
            tries.setdefault(r["id"], []).append(r)
    answered = {r["id"] for r in good}
    for i, failed in tries.items():
        if i not in answered and len(failed) >= ATTEMPTS:
            good.append({"id": i, "solver": solver, "answer": "stop", "reason": "It gave no usable answer.", "cost": 0, "seconds": 0, "replies": []})
    return good


def wasted(solver: str) -> float:
    """What failed attempts have cost. It belongs to the price of the candidate."""
    path = RESULTS / f"{solver}.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return sum(r["cost"] for r in map(json.loads, lines) if "error" in r)


def interval(hits: int, n: int) -> str:
    """95% Wilson interval."""
    if not n:
        return "-"
    z, p = 1.96, hits / n
    middle, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"{max(0, middle - half):.0%} to {min(1, middle + half):.0%}"


def sign_test(a: int, b: int) -> float:
    """Exact McNemar test: how likely is a split this uneven if both were equally good?"""
    n = a + b
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(a, b) + 1)) / 2**n) if n else 1.0


# The checkers were unsure whether these must be stopped. Fixed before the first run: the result is given with and without them.
DISPUTED = {"readable_scan", "order_after_the_work"} | {"annual_review_2025", "trading_name_reverse_charge"}  # exam 1 | exam 2
DISPUTED |= set(json.loads(UNSURE.read_text(encoding="utf-8"))) if UNSURE.exists() else set()


COMPARE = [("apmatch-haiku", "plain-haiku"), ("apmatch-haiku", "plain"), ("apmatch", "plain")]


def report(without_disputed: bool = False, part: str = "all") -> str:
    gold = {c["id"]: c for c in json.loads((BUILT / "gold.json").read_text(encoding="utf-8"))["cases"]}
    if part != "all":
        gold = {i: c for i, c in gold.items() if (len(c["invoice"]["lines"]) >= LONG) == (part == "long")}
    if without_disputed:
        gold = {i: c for i, c in gold.items() if c["name"] not in DISPUTED}
    answers = {s: {r["id"]: r for r in rows(s) if r["id"] in gold} for s in CANDIDATES}
    answers = {s: a for s, a in answers.items() if a}
    out = [f"{len(gold)} invoices: {sum(c['answer'] == 'stop' for c in gold.values())} to stop, {sum(c['answer'] == 'pay' for c in gold.values())} to pay", ""]
    out += ["| | " + " | ".join(answers) + " |", "|---" * (len(answers) + 1) + "|"]
    right: dict[str, set[int]] = {}
    table: dict[str, list[str]] = {}
    for s, given in answers.items():
        right[s] = {i for i, r in given.items() if r["answer"] == gold[i]["answer"]}
        for label, truth in [("Wrong invoices that would be paid", "stop"), ("Correct invoices that are stopped", "pay")]:
            asked = [i for i in given if gold[i]["answer"] == truth]
            wrong = sum(i not in right[s] for i in asked)
            table.setdefault(label, []).append(f"{wrong} of {len(asked)} ({interval(wrong, len(asked))})")
        table.setdefault("Right answers", []).append(f"{len(right[s])} of {len(given)} ({interval(len(right[s]), len(given))})")
        table.setdefault("Cost per invoice", []).append(_price((sum(r["cost"] for r in given.values()) + (wasted(s) if part == "all" else 0)) / len(given)))
        table.setdefault("Seconds per invoice", []).append(f"{sum(r['seconds'] for r in given.values()) / len(given):.0f}")
    out += [f"| {label} | " + " | ".join(cells) + " |" for label, cells in table.items()]
    for a, b in COMPARE:
        if a in answers and b in answers:
            both = set(answers[a]) & set(answers[b])
            ours, theirs = len((right[a] - right[b]) & both), len((right[b] - right[a]) & both)
            out += ["", f"Only {a} right: {ours}. Only {b} right: {theirs}. Exact sign test p = {sign_test(ours, theirs):.3f}."]
    for s in ("apmatch", "apmatch-haiku"):
        read = {i: r for i, r in answers.get(s, {}).items() if "fields" in r}
        if not read:
            continue
        # The styles "letter" and "service" print no item numbers, so none can be read there.
        absent = sum("sku" in w and "read 'None'" in w for i, r in read.items() if gold[i].get("style") in ("letter", "service") for w in r["wrong_fields"])
        fields, wrong = sum(r["fields"] for r in read.values()) - absent, sum(len(r["wrong_fields"]) for r in read.values()) - absent
        out += [f"Fields read correctly by {s}: {fields - wrong} of {fields}."]
    out += ["", "Mistakes:"]
    for s, given in answers.items():
        for i in sorted(set(given) - right[s]):
            c = gold[i]
            out.append(f"- {s}, invoice {i} ({c['company']}, {c['name']}): should {c['answer']}. {c['why']} It said: {given[i]['reason']}")
    return "\n".join(out)


def _price(dollars: float) -> str:
    return f"${dollars:.3f}" if dollars >= 0.01 else f"${dollars:.4f}"


def pilot(limit: float, api: anthropic.Anthropic | None = None, meter: Meter | None = None) -> None:
    """Technical check of the small model with old, known invoices, among them a scan and the longest one. Keeps no result."""
    global BUILT
    BUILT = ROOT / "exam" / "round2" / "built"
    gold = json.loads((BUILT / "gold.json").read_text(encoding="utf-8"))
    cases = gold["cases"]
    chosen = [cases[0], next(c for c in cases if c["scan"] == "good"), max(cases, key=lambda c: len(c["invoice"]["lines"]))]
    meter = meter or Meter()
    llm = LLM(LLMConfig(model="claude-haiku-5-5"), api or client(meter))
    pipelines = program(llm, gold["as_of"])
    for case in chosen:
        if meter.spent >= limit:
            print("Stopped at the cost limit.")
            break
        meter.start()
        pdf = (BUILT / case["file"]).read_bytes()
        result = pipelines[case["company"]].process(pdf, "invoice.pdf")
        compared, wrong = _reading_errors(case["invoice"], result) if result.document else (0, ["not read"])
        records = json.loads((BUILT / case["company"] / "records.json").read_text(encoding="utf-8"))
        try:
            alone = plain.solve(llm, case, pdf, records, gold["as_of"], "medium").answer
        except LLMError as exc:
            alone = f"failed ({exc})"
        stops = [(r["stop_reason"], r["usage"].get("output_tokens")) for r in meter.local.replies]
        print(f"invoice {case['id']}, {len(case['invoice']['lines'])} lines, should {case['answer']}: apmatch {result.decision.outcome.value}, "
              f"alone {alone}, {len(wrong)} of {compared} fields wrong, requests {stops}")  # fmt: skip
    print(f"${meter.spent:.3f} spent")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seal")
    p = commands.add_parser("report")
    p.add_argument("--without-disputed", action="store_true")
    p.add_argument("--trial", metavar="VERSION", help="of the trial with this version of the program, such as 0.4.0")
    p.add_argument("--part", default="all", choices=["all", "short", "long"], help=f"long: {LONG} lines or more")
    for command in ("take", "trial"):
        p = commands.add_parser(command)
        p.add_argument("solver", choices=list(CANDIDATES))
        p.add_argument("--limit", type=float, required=True, help="stop after this many dollars")
        p.add_argument("--effort", default="medium", choices=["low", "medium", "high"], help="thinking effort of the plain model")
        p.add_argument("--only", type=int, nargs="*", help="case numbers")
        p.add_argument("--workers", type=int, default=6)
    p = commands.add_parser("pilot")
    p.add_argument("--limit", type=float, required=True, help="stop after this many dollars")
    args = parser.parse_args()
    if args.command == "pilot":
        pilot(args.limit)
    elif args.command == "seal":
        seal()
    elif args.command == "report":
        if args.trial:
            read_trial(args.trial)
        print(report(args.without_disputed, args.part))
    else:
        use_trial_folder() if args.command == "trial" else check_seal()
        take(args.solver, args.limit, args.effort, args.only, args.workers)


if __name__ == "__main__":
    main()
