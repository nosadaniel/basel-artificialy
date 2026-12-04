from typing import Protocol

from pydantic import BaseModel, Field


class VendorRecord(BaseModel, frozen=True):
    """The company's reference record for one vendor.

    The real shape comes from the competition's SQLite dump, not downloaded in this
    environment yet (tasks.md 8.1); this is the assumed shape `cross_check` validates
    against, behind the `VendorLookup` interface below so a SQLite-backed implementation
    can be slotted in later without changing `cross_check` itself.
    """

    name: str
    uid: str | None = Field(default=None, description="Company identifier (UID).")
    iban: str | None = Field(default=None, description="IBAN the company pays this vendor on.")


class VendorLookup(Protocol):
    """Finds a vendor's record in the company's records."""

    def find_by_uid(self, uid: str) -> VendorRecord | None: ...

    def find_by_name(self, name: str) -> VendorRecord | None: ...
