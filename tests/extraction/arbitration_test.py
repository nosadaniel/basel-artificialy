from src.extraction.arbitration import score_completeness, select_extraction
from utils.constants import Currency
from utils.models import ExtractedParty, ExtractedPayment, InvoiceExtraction


def _extraction(*, name: str | None = None, iban: str | None = None) -> InvoiceExtraction:
    return InvoiceExtraction(
        issuer=ExtractedParty(name=name),
        payment=ExtractedPayment(iban=iban),
    )


def test_score_completeness_counts_only_required_fields() -> None:
    extraction = InvoiceExtraction(
        issuer=ExtractedParty(name="Acme", uid="CHE-123"),
        payment=ExtractedPayment(iban="CH930076201162385295700", reference="REF"),
        total=100.0,
        currency=Currency.CHF,
        number="not required",
    )
    assert score_completeness(extraction) == 5


def test_score_completeness_counts_missing_fields_as_absent() -> None:
    assert score_completeness(_extraction()) == 0


def test_select_extraction_higher_scoring_track_wins() -> None:
    weak = _extraction()
    strong = _extraction(name="Acme", iban="CH930076201162385295700")

    assert select_extraction(strong, weak) is strong
    assert select_extraction(weak, strong) is strong


def test_select_extraction_tie_defaults_to_track_a() -> None:
    track_a = _extraction(name="Acme")
    track_b = _extraction(iban="CH930076201162385295700")

    assert select_extraction(track_a, track_b) is track_a


def test_select_extraction_one_track_failed() -> None:
    extraction = _extraction(name="Acme")

    assert select_extraction(extraction, None) is extraction
    assert select_extraction(None, extraction) is extraction


def test_select_extraction_both_tracks_failed() -> None:
    assert select_extraction(None, None) is None
