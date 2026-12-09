from utils.constants import Disposition
from utils.models import InvoiceExtraction

from .validation import CheckStatus, ValidationResult


def decide(extraction: InvoiceExtraction | None, validation: ValidationResult) -> Disposition:
    """Decide `pay` or `not_pay`: `not_pay` unless every applicable check passed.

    A missing extraction, or any check that failed or could not be evaluated, means
    `not_pay` — the conservative default this project's challenge calls for.
    """
    if extraction is None:
        return Disposition.NOT_PAY

    checks = (validation.issuer_identity, validation.iban, validation.blacklist)
    if all(status == CheckStatus.PASSED for status in checks):
        return Disposition.PAY

    return Disposition.NOT_PAY
