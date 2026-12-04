from enum import StrEnum

from pydantic import BaseModel

from utils.models import InvoiceExtraction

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


def _find_vendor(records: VendorLookup, uid: str | None, name: str | None) -> VendorRecord | None:
    if uid is not None:
        vendor = records.find_by_uid(uid)
        if vendor is not None:
            return vendor

    if name is not None:
        return records.find_by_name(name)

    return None


def cross_check(extraction: InvoiceExtraction, records: VendorLookup) -> ValidationResult:
    """Validate the extraction's issuer identity and IBAN against the company's records.

    A check is `not_evaluable` when the extraction itself lacks the field it needs, or when
    a vendor is found but its record lacks the field being compared. An unknown vendor is a
    `failed` check, not `not_evaluable`: it is a real mismatch signal, not missing data.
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
            name_matches = name is None or vendor.name.casefold() == name.casefold()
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

    return ValidationResult(issuer_identity=issuer_status, iban=iban_status)
