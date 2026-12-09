import sqlite3
from collections.abc import Iterator

import pytest

from src.decision.blacklist import SqliteBlacklistLookup
from src.decision.records import SqliteVendorLookup


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE vendors (uid TEXT, name TEXT, iban TEXT)")
    connection.execute(
        "INSERT INTO vendors VALUES ('CHE-1', 'Acme AG', 'CH930076201162385295700')"
    )
    connection.execute("INSERT INTO vendors VALUES ('CHE-2', NULL, NULL)")
    connection.execute("CREATE TABLE blacklist (name TEXT, uid TEXT, iban TEXT, reason TEXT)")
    connection.execute(
        "INSERT INTO blacklist VALUES ('Shady Sarl', 'CHE-9', 'CH000000000000000000', 'fraud')"
    )
    try:
        yield connection
    finally:
        connection.close()


def test_find_vendor_by_uid(connection: sqlite3.Connection) -> None:
    vendor = SqliteVendorLookup(connection).find_by_uid("CHE-1")

    assert vendor is not None
    assert vendor.name == "Acme AG"
    assert vendor.iban == "CH930076201162385295700"


def test_find_vendor_by_uid_with_no_name_or_iban_on_file(connection: sqlite3.Connection) -> None:
    vendor = SqliteVendorLookup(connection).find_by_uid("CHE-2")

    assert vendor is not None
    assert vendor.name is None
    assert vendor.iban is None


def test_find_vendor_by_uid_not_found(connection: sqlite3.Connection) -> None:
    assert SqliteVendorLookup(connection).find_by_uid("CHE-unknown") is None


def test_find_vendor_by_name(connection: sqlite3.Connection) -> None:
    vendor = SqliteVendorLookup(connection).find_by_name("Acme AG")

    assert vendor is not None
    assert vendor.uid == "CHE-1"


def test_blacklist_find_by_uid(connection: sqlite3.Connection) -> None:
    entry = SqliteBlacklistLookup(connection).find(uid="CHE-9", iban=None, name=None)

    assert entry is not None
    assert entry.reason == "fraud"


def test_blacklist_find_by_iban(connection: sqlite3.Connection) -> None:
    entry = SqliteBlacklistLookup(connection).find(
        uid=None, iban="CH000000000000000000", name=None
    )

    assert entry is not None
    assert entry.reason == "fraud"


def test_blacklist_find_no_match(connection: sqlite3.Connection) -> None:
    entry = SqliteBlacklistLookup(connection).find(uid="CHE-1", iban=None, name=None)

    assert entry is None
