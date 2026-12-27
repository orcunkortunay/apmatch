"""Find the company rule behind a finding, so the reviewer sees the source and not just a claim.

BM25 over Markdown sections. Policies are a few pages long, so this needs no embedding service, works
offline and always returns the same section for the same question.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from .models import Citation

_STOP = set(
    "a an and are as at be been by for from has have if in into is it its may must no not of on or our "
    "shall should than that the then there these this to until we when which will with you".split()
)


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z]+|\d+(?:\.\d+)?", text.lower())
    stemmed = []
    for word in words:
        if word in _STOP:
            continue
        for suffix in ("ing", "ies", "es", "ed", "s"):
            if len(word) - len(suffix) >= 4 and word.endswith(suffix):
                word = word[: -len(suffix)] + ("y" if suffix == "ies" else "")
                break
        stemmed.append(word.rstrip("e") if len(word) > 4 else word)
    return stemmed


class PolicyLibrary:
    def __init__(self, folder: Path) -> None:
        self.sections: list[Citation] = []
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            self.sections += self._split(path)
        # Headings carry most of the meaning in a policy, so they count three times.
        self._bags = [Counter(_tokens(f"{s.section} " * 3 + s.text)) for s in self.sections]
        self._lengths = [sum(bag.values()) for bag in self._bags]
        self._average = sum(self._lengths) / len(self._lengths) if self._lengths else 1
        self._document_frequency = Counter(term for bag in self._bags for term in bag)

    @staticmethod
    def _split(path: Path) -> list[Citation]:
        sections, title, body = [], None, []
        for line in [*path.read_text(encoding="utf-8").splitlines(), "## "]:
            heading = re.match(r"##+\s*(.*)", line)
            if heading:
                text = "\n".join(body).strip()
                if title and text:
                    sections.append(Citation(document=path.name, section=title, text=text))
                title, body = heading.group(1).strip(), []
            else:
                body.append(line)
        return sections

    def search(self, query: str, limit: int = 3) -> list[Citation]:
        terms = set(_tokens(query))
        scored = []
        for index, bag in enumerate(self._bags):
            score = 0.0
            for term in terms & set(bag):
                df = self._document_frequency[term]
                idf = math.log(1 + (len(self._bags) - df + 0.5) / (df + 0.5))
                tf = bag[term]
                score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * self._lengths[index] / self._average))
            if score > 0:
                scored.append((score, index))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [self.sections[index] for _, index in scored[:limit]]

    def get(self, reference: str) -> Citation | None:
        document, _, section = reference.partition("#")
        for item in self.sections:
            if item.document == document and item.section.casefold() == section.strip().casefold():
                return item
        return None
