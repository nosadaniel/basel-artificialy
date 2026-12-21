import sqlite3
from typing import Protocol

from pydantic import BaseModel, Field


class VendorRecord(BaseModel, frozen=True):
    """The company's reference record for one vendor.

    The real shape comes from the competition's SQLite dump (`vendors` table); this is the
    shape `cross_check` validates against, behind the `VendorLookup` interface below so a
    different source could be slotted in later without changing `cross_check` itself.
    """

    name: str | None = Field(default=None, description="Legal name, when on file.")
    uid: str | None = Field(default=None, description="Company identifier (UID).")
    iban: str | None = Field(default=None, description="IBAN the company pays this vendor on.")


class VendorLookup(Protocol):
    """Finds a vendor's record in the company's records."""

    def find_by_uid(self, uid: str) -> VendorRecord | None: ...

    def find_by_name(self, name: str) -> VendorRecord | None: ...


class SqliteVendorLookup:
    """`VendorLookup` backed by the real `vendors` table of the competition's SQLite dump.

    `uid` is the reliable lookup key (always populated, unique in the dump); `name` is
    sparse (populated on fewer than half the rows), so `find_by_name` often finds nothing —
    that's expected, not a bug.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def find_by_uid(self, uid: str) -> VendorRecord | None:
        row = self._connection.execute(
            "SELECT name, uid, iban FROM vendors WHERE uid = ?", (uid,)
        ).fetchone()
        return self._to_record(row)

    def find_by_name(self, name: str) -> VendorRecord | None:
        row = self._connection.execute(
            "SELECT name, uid, iban FROM vendors WHERE name = ?", (name,)
        ).fetchone()
        return self._to_record(row)

    @staticmethod
    def _to_record(row: tuple[str | None, str | None, str | None] | None) -> VendorRecord | None:
        if row is None:
            return None

        name, uid, iban = row
        return VendorRecord(name=name, uid=uid, iban=iban)
