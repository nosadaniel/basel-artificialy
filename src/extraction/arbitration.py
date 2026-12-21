from utils.models import InvoiceExtraction

REQUIRED_FIELDS = ("issuer.name", "issuer.uid", "payment.iban", "total", "currency")


def score_completeness(extraction: InvoiceExtraction) -> int:
    """Count how many of `REQUIRED_FIELDS` are present (non-`None`) on `extraction`."""
    present = (
        extraction.issuer.name,
        extraction.issuer.uid,
        extraction.payment.iban,
        extraction.total,
        extraction.currency,
    )
    return sum(value is not None for value in present)


def select_extraction(
    track_a: InvoiceExtraction | None, track_b: InvoiceExtraction | None
) -> InvoiceExtraction | None:
    """Pick the whole winning extraction between Track A and Track B for one invoice.

    If only one track produced an extraction, it wins without a score comparison. If both
    did, the one scoring higher on `score_completeness` wins; on a tie, Track A wins by
    default. If neither did, the result is `None`.
    """
    if track_a is None or track_b is None:
        return track_a if track_a is not None else track_b

    return track_a if score_completeness(track_a) >= score_completeness(track_b) else track_b
