from src.decision.records import VendorRecord
from src.decision.validation import CheckStatus, cross_check
from utils.models import ExtractedParty, ExtractedPayment, InvoiceExtraction

_VENDOR = VendorRecord(name="Jelmini & Ferrari Sagl", uid="CHE-476.628.204", iban="CH9300762011623852957")


class _FakeRecords:
    def __init__(self, vendors: list[VendorRecord]) -> None:
        self._vendors = vendors

    def find_by_uid(self, uid: str) -> VendorRecord | None:
        return next((vendor for vendor in self._vendors if vendor.uid == uid), None)

    def find_by_name(self, name: str) -> VendorRecord | None:
        return next(
            (vendor for vendor in self._vendors if vendor.name.casefold() == name.casefold()),
            None,
        )


def _extraction(name: str | None, uid: str | None, iban: str | None) -> InvoiceExtraction:
    return InvoiceExtraction(
        issuer=ExtractedParty(name=name, uid=uid),
        payment=ExtractedPayment(iban=iban),
    )


def test_matching_vendor_and_iban_both_pass() -> None:
    extraction = _extraction(_VENDOR.name, _VENDOR.uid, _VENDOR.iban)

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.issuer_identity == CheckStatus.PASSED
    assert result.iban == CheckStatus.PASSED


def test_mismatched_iban_fails_without_affecting_issuer_identity() -> None:
    extraction = _extraction(_VENDOR.name, _VENDOR.uid, "CH0000000000000000000")

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.issuer_identity == CheckStatus.PASSED
    assert result.iban == CheckStatus.FAILED


def test_mismatched_name_fails_issuer_identity() -> None:
    extraction = _extraction("Someone Else SA", _VENDOR.uid, _VENDOR.iban)

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.issuer_identity == CheckStatus.FAILED


def test_unknown_vendor_fails_rather_than_not_evaluable() -> None:
    extraction = _extraction("Nobody Knows AG", None, "CH9300762011623852957")

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.issuer_identity == CheckStatus.FAILED
    assert result.iban == CheckStatus.FAILED


def test_missing_issuer_fields_are_not_evaluable() -> None:
    extraction = _extraction(None, None, _VENDOR.iban)

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.issuer_identity == CheckStatus.NOT_EVALUABLE


def test_missing_iban_is_not_evaluable() -> None:
    extraction = _extraction(_VENDOR.name, _VENDOR.uid, None)

    result = cross_check(extraction, _FakeRecords([_VENDOR]))

    assert result.iban == CheckStatus.NOT_EVALUABLE


def test_vendor_found_but_without_an_iban_on_file_is_not_evaluable() -> None:
    vendor_without_iban = VendorRecord(name=_VENDOR.name, uid=_VENDOR.uid, iban=None)
    extraction = _extraction(_VENDOR.name, _VENDOR.uid, "CH9300762011623852957")

    result = cross_check(extraction, _FakeRecords([vendor_without_iban]))

    assert result.iban == CheckStatus.NOT_EVALUABLE
