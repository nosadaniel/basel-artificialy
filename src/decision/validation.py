from enum import StrEnum

from pydantic import BaseModel

from utils.models import InvoiceExtraction

from .blacklist import BlacklistLookup
from .records import VendorLookup, VendorRecord


class CheckStatus(StrEnum):
    """The outcome of one cross-check against the company's records."""

    PASSED = "passed"
    FAILED = "failed"
    NOT_EVALUABLE = "not_evaluable"


class ValidationResult(BaseModel, frozen=True):
    """How an invoice's extracted fields hold up against the company's records."""

    issuer_identity: CheckStatus
    iban: CheckStatus
    blacklist: CheckStatus


def _find_vendor(records: VendorLookup, uid: str | None, name: str | None) -> VendorRecord | None:
    if uid is not None:
        vendor = records.find_by_uid(uid)
        if vendor is not None:
            return vendor

    if name is not None:
        return records.find_by_name(name)

    return None


def _check_blacklist(
    blacklist: BlacklistLookup, uid: str | None, iban: str | None, name: str | None
) -> CheckStatus:
    if uid is None and iban is None and name is None:
        return CheckStatus.NOT_EVALUABLE

    entry = blacklist.find(uid, iban, name)
    return CheckStatus.FAILED if entry is not None else CheckStatus.PASSED


def cross_check(
    extraction: InvoiceExtraction, records: VendorLookup, blacklist: BlacklistLookup
) -> ValidationResult:
    """Validate the extraction's issuer identity, IBAN and blacklist status.

    A check is `not_evaluable` when the extraction itself lacks the field(s) it needs, or
    when a vendor is found but its record lacks the field being compared. An unknown vendor
    is a `failed` check, not `not_evaluable`: it is a real mismatch signal, not missing data.
    The blacklist check is independent of the other two — a blacklisted vendor fails that
    check regardless of whether its identity or IBAN also matched the company's records.
    """
    name, uid = extraction.issuer.name, extraction.issuer.uid

    if name is None and uid is None:
        issuer_status = CheckStatus.NOT_EVALUABLE
    else:
        vendor = _find_vendor(records, uid, name)
        if vendor is None:
            issuer_status = CheckStatus.FAILED
        else:
            uid_matches = uid is None or vendor.uid is None or vendor.uid == uid
            name_matches = (
                name is None or vendor.name is None or vendor.name.casefold() == name.casefold()
            )
            issuer_status = (
                CheckStatus.PASSED if uid_matches and name_matches else CheckStatus.FAILED
            )

    iban = extraction.payment.iban
    if iban is None:
        iban_status = CheckStatus.NOT_EVALUABLE
    else:
        vendor = _find_vendor(records, uid, name)
        if vendor is None:
            iban_status = CheckStatus.FAILED
        elif vendor.iban is None:
            iban_status = CheckStatus.NOT_EVALUABLE
        else:
            iban_status = CheckStatus.PASSED if vendor.iban == iban else CheckStatus.FAILED

    blacklist_status = _check_blacklist(blacklist, uid, iban, name)

    return ValidationResult(
        issuer_identity=issuer_status, iban=iban_status, blacklist=blacklist_status
    )
