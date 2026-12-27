"""Who may use the web screen, and in which role for which company.

As long as nobody is entered, there is no login, and the server only answers on its own computer. Passwords are stored
as salted scrypt hashes, sessions and API tokens as hashes, so the file gives nobody access.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
import unicodedata
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .models import Model

# Roles besides the approval levels of a company.
CLERK = "clerk"  # adds invoices, puts them on hold, returns and rejects them, but approves nothing
VIEWER = "viewer"  # only looks, for example an auditor
SESSION_HOURS = 12
TOKEN_DAYS = 365
MIN_PASSWORD = 12
TRIES, TRIES_MINUTES = 5, 15

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (key TEXT PRIMARY KEY, name TEXT NOT NULL, password TEXT, roles TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS access (hash TEXT PRIMARY KEY, user TEXT NOT NULL REFERENCES users(key), expires REAL NOT NULL);
"""


class User(Model):
    name: str
    roles: dict[str, str]  # company -> role


class UserError(Exception):
    pass


class TooManyTries(UserError):
    pass


def _scrypt(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=2**26).hex()


def _hashed(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_scrypt(password, salt)}"


def _matches(password: str, stored: str) -> bool:
    salt, _, wanted = stored.partition("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)), wanted)


def _key(name: str) -> str:
    """One person, however the name is typed. SQLite itself only knows that A is a, not that Ö is ö."""
    return unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", " ".join(name.split())).casefold())


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()  # the token is random, so it needs no salt


class Users:
    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "users.db"
        self._lock = threading.RLock()
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._hashing = threading.Semaphore(4)  # each run needs 32 MB, and strangers can start one
        self._nobody = _hashed(secrets.token_hex())  # so that an unknown name takes as long as a wrong password
        with self._open() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            db = sqlite3.connect(self.path)
            db.row_factory = sqlite3.Row
            try:
                with db:
                    yield db
            finally:
                db.close()

    def exist(self) -> bool:
        with self._open() as db:
            return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None

    def list(self) -> list[User]:
        with self._open() as db:
            return [User(name=r["name"], roles=json.loads(r["roles"])) for r in db.execute("SELECT * FROM users ORDER BY name")]

    def save(self, name: str, roles: dict[str, str], password: str | None) -> None:
        """Add or change a user. Everyone is signed out by a change. Without a password, only tokens give access."""
        name = " ".join(name.split())
        if not name:
            raise UserError("The name is empty.")
        if password is not None and len(password) < MIN_PASSWORD:
            raise UserError(f"The password needs at least {MIN_PASSWORD} characters.")
        with self._open() as db:
            db.execute("DELETE FROM access WHERE user=?", (_key(name),))
            db.execute(
                "INSERT INTO users VALUES (?,?,?,?) ON CONFLICT(key)"
                " DO UPDATE SET name=excluded.name, password=excluded.password, roles=excluded.roles",
                (_key(name), name, None if password is None else _hashed(password), json.dumps(roles)),
            )

    def remove(self, name: str) -> None:
        with self._open() as db:
            db.execute("DELETE FROM access WHERE user=?", (_key(name),))
            if not db.execute("DELETE FROM users WHERE key=?", (_key(name),)).rowcount:
                raise UserError(f"There is no user '{name}'.")

    def sign_in(self, name: str, password: str) -> str | None:
        """The secret for the session cookie, or None if the name or password is wrong."""
        key, now = _key(name), time.time()
        with self._lock:
            for known in [k for k, times in self._failures.items() if times[-1] < now - TRIES_MINUTES * 60]:
                del self._failures[known]
            if len(self._failures.get(key, [])) >= TRIES:
                raise TooManyTries(f"Too many attempts. Try again in {TRIES_MINUTES} minutes.")
            self._failures[key].append(now)  # counted before the slow part, so that parallel attempts count too
        with self._open() as db:
            row = db.execute("SELECT * FROM users WHERE key=?", (key,)).fetchone()
        usable = row is not None and row["password"] is not None
        with self._hashing:
            correct = _matches(password, row["password"] if usable else self._nobody)
        if not correct or not usable:
            return None
        with self._lock:
            self._failures.pop(key, None)
        return self._grant(key, SESSION_HOURS * 3600)

    def token(self, name: str) -> str:
        """A secret for programs, sent as 'Authorization: Bearer ...'."""
        if not any(_key(user.name) == _key(name) for user in self.list()):
            raise UserError(f"There is no user '{name}'.")
        return self._grant(_key(name), TOKEN_DAYS * 86400)

    def _grant(self, key: str, seconds: float) -> str:
        secret = secrets.token_urlsafe(32)
        with self._open() as db:
            db.execute("DELETE FROM access WHERE expires<?", (time.time(),))
            db.execute("INSERT INTO access VALUES (?,?,?)", (_digest(secret), key, time.time() + seconds))
        return secret

    def by_secret(self, secret: str) -> User | None:
        with self._open() as db:
            row = db.execute(
                "SELECT users.name, roles FROM access JOIN users ON users.key = access.user WHERE hash=? AND expires>?",
                (_digest(secret), time.time()),
            ).fetchone()
        return User(name=row["name"], roles=json.loads(row["roles"])) if row else None

    def sign_out(self, secret: str) -> None:
        with self._open() as db:
            db.execute("DELETE FROM access WHERE hash=?", (_digest(secret),))
