"""Run today's program on the saved replies of an exam. Free, sends nothing. Run: python -m exam.replay

It shows whether a change breaks an invoice that was right before. It is no new exam: the program was corrected with
these invoices. Some replies were never given by the real model in the exam, so others stand in:

- What do the words mean? (new in version 3) For exams 1 and 2 a separate Claude agent answered: `meaning_answers.json`.
- Second check of an invoice that the program of that time had stopped: the answer of the model on its own.
- Is the objection only about a sum? (new in version 4) Nobody was asked, so "no" is assumed, the stricter answer.
"""

from __future__ import annotations

import json
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from apmatch import meaning
from apmatch.extraction import llm as reader
from apmatch.llm import LLMError
from apmatch.models import Outcome, Severity
from apmatch.pipeline import Pipeline
from apmatch.second_check import Verdict
from exam import build, run
from exam.world import PLACE, ROUND


class SavedReplies:
    """Stands in for the model."""

    def __init__(self, config: Any, texts: list[str], plain: dict, answers: dict | None) -> None:
        self.config, self.texts, self.plain, self.answers = config, texts, plain, answers

    def take_usage(self) -> dict[str, int]:
        return {}

    def parse(self, schema: Any, system: str, content: list, effort: str) -> Any:
        first_field = next(iter(schema.model_fields))
        saved = next((t for t in self.texts if t.lstrip().startswith(f'{{"{first_field}"')), None)
        if schema is meaning.Answers and self.answers is not None:
            return schema.model_validate(self.answers)
        if saved is not None:
            return schema(**{"only_sums": False, **json.loads(saved)}) if schema is Verdict else schema.model_validate_json(saved)
        if schema is not Verdict:
            raise LLMError("no saved answer")
        return Verdict(answer=self.plain["answer"], reason=self.plain["reason"], policy=None, team="accounts_payable",
                       only_sums=False)  # fmt: skip


def main() -> None:
    if ROUND == "1":  # the ERP data of exam 1 had no trading names, see docs/EVALUATION.md
        build.OUT = Path(tempfile.mkdtemp()) / "built"
        build.build()
    gold = json.loads((build.OUT / "gold.json").read_text(encoding="utf-8"))
    solvers = ("apmatch-haiku", "plain-haiku") if ROUND == "3" else ("apmatch", "plain")
    ours, plain = ({r["id"]: r for r in run.rows(solver)} for solver in solvers)
    saved = PLACE / "meaning_answers.json"
    meanings = {x["id"]: x["answers"] for x in json.loads(saved.read_text(encoding="utf-8"))} if saved.exists() else {}
    wrong = {"pay": [], "stop": []}
    for case in gold["cases"]:
        profile = run.company(case["company"], build.OUT)
        profile.llm.investigate = "never"
        texts = [b["text"] for r in ours[case["id"]]["replies"] for b in r["content"] or [] if b["type"] == "text"]
        replies = SavedReplies(profile.llm, texts, plain[case["id"]], meanings.get(case["id"]))
        pdf = (build.OUT / case["file"]).read_bytes()
        document = reader.read_pdf_llm(pdf, replies, profile)
        pipeline = Pipeline(profile, None, date.fromisoformat(gold["as_of"]))
        pipeline.llm = replies
        result = pipeline.process(pdf, "invoice.pdf", document=document)
        if (result.decision.outcome is Outcome.APPROVE) != (case["answer"] == "pay"):
            reasons = [f.message for f in result.findings if f.severity is not Severity.INFO]
            wrong[case["answer"]].append(f"  invoice {case['id']}, {case['name']}: {' | '.join(reasons)}")
    total = len(gold["cases"])
    print(f"Exam {ROUND}: {total - sum(map(len, wrong.values()))} of {total} as expected")
    print("Wrong invoices that would be paid:", len(wrong["stop"]), *wrong["stop"], sep="\n")
    print("Correct invoices that are stopped:", len(wrong["pay"]), *wrong["pay"], sep="\n")


if __name__ == "__main__":
    main()
