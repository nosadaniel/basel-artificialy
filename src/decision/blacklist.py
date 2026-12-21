import sqlite3
from typing import Protocol

from pydantic import BaseModel


class BlacklistEntry(BaseModel, frozen=True):
    """One entry of the company's vendor blacklist, with the reason it was added."""

    name: str
    uid: str
    iban: str
    reason: str


class BlacklistLookup(Protocol):
    """Finds a blacklist entry matching an invoice's identifying fields, if any."""

    def find(
        self, uid: str | None, iban: str | None, name: str | None
    ) -> BlacklistEntry | None: ...


class SqliteBlacklistLookup:
    """`BlacklistLookup` backed by the real `blacklist` table of the competition's SQLite
    dump. Every field of that table is always populated, so a match on any one of uid, iban
    or name is a real signal.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def find(self, uid: str | None, iban: str | None, name: str | None) -> BlacklistEntry | None:
        queries = (
            ("SELECT name, uid, iban, reason FROM blacklist WHERE uid = ?", uid),
            ("SELECT name, uid, iban, reason FROM blacklist WHERE iban = ?", iban),
            ("SELECT name, uid, iban, reason FROM blacklist WHERE name = ?", name),
        )
        for query, value in queries:
            if value is None:
                continue

            row = self._connection.execute(query, (value,)).fetchone()
            if row is not None:
                name_, uid_, iban_, reason = row
                return BlacklistEntry(name=name_, uid=uid_, iban=iban_, reason=reason)

        return None
