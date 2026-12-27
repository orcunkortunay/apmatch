"""Queue, human decisions and audit trail in SQLite.

Every event stores the hash of the one before it, so a later change to the history can be detected.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from .checks import same_number
from .config import CompanyProfile
from .models import Correction, Model, Outcome, PostedInvoice, Result
from .normalize import role_name
from .pipeline import as_posted

Status = Literal["open", "on_hold", "approved", "rejected", "returned"]
ACTIONS: dict[str, Status] = {"approve": "approved", "hold": "on_hold", "reject": "rejected", "return": "returned"}
UNDECIDED = ("open", "on_hold")

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY, company TEXT NOT NULL, created_at TEXT NOT NULL, filename TEXT NOT NULL,
    sha256 TEXT NOT NULL, status TEXT NOT NULL, result TEXT NOT NULL, UNIQUE (company, sha256)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id), at TEXT NOT NULL, actor TEXT NOT NULL,
    action TEXT NOT NULL, detail TEXT NOT NULL, previous TEXT NOT NULL, hash TEXT NOT NULL
);
"""


class Item(Model):
    id: int
    company: str
    created_at: str
    filename: str
    status: Status
    result: Result


class Event(Model):
    id: int
    item_id: int
    at: str
    actor: str
    action: str
    detail: dict[str, Any]


class NotAllowed(Exception):
    """The decision breaks an approval rule."""


def _digest(previous: str, item_id: int, at: str, actor: str, action: str, detail: str) -> str:
    return hashlib.sha256(json.dumps([previous, item_id, at, actor, action, detail]).encode()).hexdigest()


class Outdated(NotAllowed):
    """Somebody else was faster."""


class Store:
    def __init__(self, folder: Path) -> None:
        self.files = folder / "files"
        self.files.mkdir(parents=True, exist_ok=True)
        self.path = folder / "apmatch.db"
        self._lock = threading.RLock()
        with self._open() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            db = sqlite3.connect(self.path)
            db.row_factory = sqlite3.Row
            try:
                with db:  # commit on success, roll back on an error
                    yield db
            finally:
                db.close()

    @staticmethod
    def _event(db: sqlite3.Connection, item_id: int, actor: str, action: str, detail: dict[str, Any]) -> None:
        last = db.execute("SELECT hash FROM events ORDER BY id DESC LIMIT 1").fetchone()
        previous, at, body = last["hash"] if last else "", _now(), json.dumps(detail, ensure_ascii=False)
        db.execute(
            "INSERT INTO events (item_id, at, actor, action, detail, previous, hash) VALUES (?,?,?,?,?,?,?)",
            (item_id, at, actor, action, body, previous, _digest(previous, item_id, at, actor, action, body)),
        )

    @staticmethod
    def _item(row: sqlite3.Row) -> Item:
        fields = {key: row[key] for key in ("id", "company", "created_at", "filename", "status")}
        return Item(**fields, result=Result.model_validate_json(row["result"]))

    def find(self, company: str, data: bytes) -> Item | None:
        with self._open() as db:
            row = db.execute(
                "SELECT * FROM items WHERE company=? AND sha256=?",
                (company, hashlib.sha256(data).hexdigest()),
            ).fetchone()
        return self._item(row) if row else None

    def add(self, data: bytes, result: Result, added_by: str | None = None) -> Item:
        (self.files / result.sha256).write_bytes(data)
        with self._open() as db:
            cursor = db.execute(
                "INSERT INTO items (company, created_at, filename, sha256, status, result) VALUES (?,?,?,?,'open',?)",
                (result.company_id, _now(), result.filename, result.sha256, result.model_dump_json()),
            )
            item_id = cursor.lastrowid
            detail = {
                "recommendation": result.decision.outcome.value,
                "findings": [f.code for f in result.findings],
            }
            if added_by:
                detail["added_by"] = added_by
            self._event(db, item_id, "apmatch", "processed", detail)
        return self.get(result.company_id, item_id)

    def get(self, company: str, item_id: int) -> Item | None:
        with self._open() as db:
            row = db.execute("SELECT * FROM items WHERE company=? AND id=?", (company, item_id)).fetchone()
        return self._item(row) if row else None

    def list(self, company: str) -> list[Item]:
        with self._open() as db:
            rows = db.execute("SELECT * FROM items WHERE company=? ORDER BY id DESC", (company,)).fetchall()
        return [self._item(row) for row in rows]

    def content(self, item: Item) -> bytes:
        return (self.files / item.result.sha256).read_bytes()

    def events(self, item_id: int) -> list[Event]:
        with self._open() as db:
            rows = db.execute("SELECT * FROM events WHERE item_id=? ORDER BY id", (item_id,)).fetchall()
        return [
            Event(
                **{k: r[k] for k in ("id", "item_id", "at", "actor", "action")},
                detail=json.loads(r["detail"]),
            )
            for r in rows
        ]

    def waiting_for(self, item_id: int) -> str:
        """The comment of whoever put the invoice on hold last."""
        return next((e.detail["comment"] for e in reversed(self.events(item_id)) if e.action == "on_hold"), "")

    def _since(self) -> dict[int, int]:
        """The event with which each entry got its present content or came back. An entry was compared with everything that
        was there before that, so of two entries at least one was always compared with the other."""
        with self._open() as db:
            rows = db.execute(
                "SELECT item_id, MAX(id) AS last FROM events WHERE action IN ('processed', 'corrected', 'reopened')"
                " OR (action = 'checked again' AND json_extract(detail, '$.compared_with_all')) GROUP BY item_id"
            ).fetchall()
        return {row["item_id"]: row["last"] for row in rows}

    def queued(self, company: str, vendor_id: str, again: int | None = None, with_all: bool = False) -> list[PostedInvoice]:
        """Invoices that may still be paid. Rejected and returned ones may be sent again under the same number.

        `again` is the invoice being checked again: only older entries and approved ones count against it,
        otherwise two copies would each be called the duplicate of the other. `with_all`: newer entries count too,
        because they were never compared with what this invoice says now.
        """
        since = self._since()
        found = []
        for item in self.list(company):
            counts = again is None or with_all or since[item.id] < since[again]
            relevant = item.status == "approved" or item.status in UNDECIDED and counts
            if not relevant or item.id == again or item.result.vendor_id != vendor_id:
                continue
            posted = as_posted(item.result)
            if posted is None:
                continue
            if item.status in UNDECIDED:
                # Its number still counts, because a person may override. Its quantities do not if it is blocked: a rejected
                # copy must not use up the order. And nothing may make room on the order before it is approved.
                blocked = item.result.decision.outcome is Outcome.REJECT
                posted.quantities = {k: v for k, v in posted.quantities.items() if v > 0 and not blocked}
                posted.amounts = {k: v for k, v in posted.amounts.items() if k in posted.quantities}
            found.append(posted)
        return found

    def still_as_seen(self, item_id: int, seen: int | None) -> None:
        with self._open() as db:
            self._unchanged_since(db, item_id, seen)

    @staticmethod
    def _unchanged_since(db: sqlite3.Connection, item_id: int, seen: int | None) -> None:
        """`seen` is the last event on the page where somebody clicked. Nobody should decide about something they did not see."""
        last = db.execute("SELECT MAX(id) FROM events WHERE item_id=?", (item_id,)).fetchone()[0]
        if seen is not None and seen != last:
            raise Outdated("Somebody changed this invoice in the meantime. Look at it again.")

    @staticmethod
    def _outcome(item: Item, result: Result) -> dict[str, Any]:
        """For the history. The cost of the earlier checks stays counted."""
        result.usage = dict(Counter(item.result.usage) + Counter(result.usage))
        return {
            "before": item.result.decision.outcome.value,
            "recommendation": result.decision.outcome.value,
            "findings": [f.code for f in result.findings],
        }

    def update_result(
        self, item: Item, result: Result, actor: str = "apmatch", changes: list[Correction] | None = None,
        seen: int | None = None, with_all: bool = False,
    ) -> Item:  # fmt: skip
        """Store the outcome of checking an open invoice again, after `changes` by a person if there are any."""
        detail = self._outcome(item, result)
        if changes:
            detail["changes"] = [c.model_dump(exclude={"by", "field"}) for c in changes]
        elif with_all:
            detail["compared_with_all"] = True
        with self._open() as db:
            self._unchanged_since(db, item.id, seen)
            changed = db.execute(
                "UPDATE items SET result=? WHERE id=? AND status IN ('open', 'on_hold')", (result.model_dump_json(), item.id)
            ).rowcount
            if not changed:
                raise NotAllowed("Only invoices that are still open can be checked again.")
            self._event(db, item.id, actor, "corrected" if changes else "checked again", detail)
        return self.get(item.company, item.id)

    def _approved_twin(self, item: Item) -> Item | None:
        """An approved entry with the same vendor and invoice number: paying both would pay twice. Under another vendor
        number with the same tax ID, the total must be the same, because companies of a group may share a tax ID."""
        own = as_posted(item.result)
        if own is None:
            return None
        for other in self.list(item.company):
            posted = as_posted(other.result) if other.status == "approved" and other.id != item.id else None
            if posted is None or same_number(posted, own) != "yes":
                continue
            twin = posted.vendor_id in item.result.same_vendor and posted.gross_total == own.gross_total
            if posted.vendor_id == own.vendor_id or twin:
                return other
        return None

    def decide(
        self, profile: CompanyProfile, item_id: int, action: str, actor: str, role: str, comment: str, seen: int | None = None
    ) -> Item:
        actor, comment = actor.strip(), comment.strip()
        if action not in ACTIONS:
            raise NotAllowed(f"Unknown action '{action}'.")
        if not actor:
            raise NotAllowed("Enter your name. Every decision is recorded.")
        with self._open() as db:
            row = db.execute(
                "SELECT * FROM items WHERE company=? AND id=?", (profile.company.id, item_id)
            ).fetchone()
            if row is None:
                raise NotAllowed("This invoice does not exist.")
            item = self._item(row)
            if item.status not in UNDECIDED:
                raise NotAllowed(f"This invoice is already {item.status}.")
            self._unchanged_since(db, item_id, seen)
            if action == "approve":
                check_authority(profile, item.result, role)
                if profile.approval.four_eyes:
                    past = db.execute("SELECT actor, action, detail FROM events WHERE item_id=? ORDER BY id", (item_id,)).fetchall()
                    if (json.loads(past[0]["detail"]).get("added_by") or "").casefold() == actor.casefold():
                        raise NotAllowed("You added this invoice, so someone else has to approve it.")
                    if any(e["action"] == "corrected" and e["actor"].casefold() == actor.casefold() for e in past):
                        raise NotAllowed("You corrected this invoice, so someone else has to approve it.")
                if twin := self._approved_twin(item):
                    raise NotAllowed(f"Entry {twin.id} with the same invoice number is already approved.")
                if item.result.decision.outcome is not Outcome.APPROVE and not comment:
                    raise NotAllowed("Explain why this invoice can be paid despite its findings.")
            elif action == "hold" and not comment:
                raise NotAllowed("Say what you are waiting for, and from whom.")
            elif not comment:
                raise NotAllowed("Give a reason, so that the vendor and your colleagues can follow it.")
            db.execute("UPDATE items SET status=? WHERE id=?", (ACTIONS[action], item_id))
            detail = {"role": role, "comment": comment, "recommendation": item.result.decision.outcome.value}
            self._event(db, item_id, actor, ACTIONS[action], detail)
        return self.get(profile.company.id, item_id)

    def may_reopen(self, item: Item, actor: str, comment: str, seen: int | None = None) -> None:
        with self._open() as db:
            self._may_reopen(db, item, actor, comment, seen)

    def _may_reopen(self, db: sqlite3.Connection, item: Item, actor: str, comment: str, seen: int | None) -> None:
        if not actor:
            raise NotAllowed("Enter your name. Every decision is recorded.")
        if not comment:
            raise NotAllowed("Say why the decision is taken back.")
        if db.execute("SELECT status FROM items WHERE id=?", (item.id,)).fetchone()["status"] in UNDECIDED:
            raise NotAllowed("This invoice is still open.")
        if db.execute("SELECT 1 FROM events WHERE item_id=? AND action='exported'", (item.id,)).fetchone():
            raise NotAllowed("This invoice was already exported. Stop it in the ERP.")
        self._unchanged_since(db, item.id, seen)

    def reopen(self, item: Item, result: Result, actor: str, comment: str, seen: int | None = None) -> Item:
        """Take a decision back. `result` is from a new check, because other invoices may have come in since. After the
        export it is too late, because the ERP already has the invoice."""
        detail = {"comment": comment, **self._outcome(item, result)}
        with self._open() as db:
            self._may_reopen(db, item, actor, comment, seen)
            db.execute("UPDATE items SET status='open', result=? WHERE id=?", (result.model_dump_json(), item.id))
            self._event(db, item.id, actor, "reopened", detail)
        return self.get(item.company, item.id)

    def decided_at(self, company: str) -> dict[int, str]:
        """When each invoice was approved, rejected or returned."""
        with self._open() as db:
            rows = db.execute(
                "SELECT item_id, at FROM events JOIN items ON items.id = item_id"
                " WHERE company=? AND action IN ('approved', 'rejected', 'returned') ORDER BY events.id",
                (company,),
            ).fetchall()
        return {row["item_id"]: row["at"] for row in rows}

    def exported(self, company: str) -> dict[int, str]:
        """When each invoice went to the ERP."""
        with self._open() as db:
            rows = db.execute(
                "SELECT item_id, at FROM events JOIN items ON items.id = item_id"
                " WHERE company=? AND action='exported' ORDER BY events.id",
                (company,),
            ).fetchall()
        return {row["item_id"]: row["at"] for row in rows}

    def export(self, company: str) -> list[Item]:
        """Approved invoices that were not exported before. They are marked, so that none is posted twice."""
        with self._open() as db:
            rows = db.execute(
                "SELECT * FROM items WHERE company=? AND status='approved' AND id NOT IN"
                " (SELECT item_id FROM events WHERE action='exported') ORDER BY id",
                (company,),
            ).fetchall()
            for row in rows:
                self._event(db, row["id"], "apmatch", "exported", {})
        return [self._item(row) for row in rows]

    def verify_audit_trail(self) -> int | None:
        """The ID of the first event that does not fit the chain, or None if all is well."""
        with self._open() as db:
            previous = ""
            for row in db.execute("SELECT * FROM events ORDER BY id"):
                expected = _digest(
                    previous, row["item_id"], row["at"], row["actor"], row["action"], row["detail"]
                )
                if row["previous"] != previous or row["hash"] != expected:
                    return row["id"]
                previous = row["hash"]
        return None


def required_role(profile: CompanyProfile, result: Result) -> str:
    """The lowest role that may approve this invoice."""
    needed = result.decision.approver_role
    if result.decision.outcome is Outcome.REJECT or (result.document and result.document.stopped_before):
        override = profile.approval.override_role or profile.approval.roles[-1]
        needed = max(needed, override, key=profile.approval.roles.index)
    return needed


def or_higher(profile: CompanyProfile, role: str) -> str:
    return role_name(role) + ("" if role == profile.approval.roles[-1] else " or higher")


def check_authority(profile: CompanyProfile, result: Result, role: str) -> None:
    roles, needed = profile.approval.roles, required_role(profile, result)
    if role not in roles or roles.index(role) < roles.index(needed):
        raise NotAllowed(f"This needs approval by: {or_higher(profile, needed)}.")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
