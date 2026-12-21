from src.decision.decide import decide
from src.decision.validation import CheckStatus, ValidationResult
from utils.constants import Disposition
from utils.models import InvoiceExtraction

_SOME_EXTRACTION = InvoiceExtraction(number="00015")

_ALL_PASSED = ValidationResult(
    issuer_identity=CheckStatus.PASSED, iban=CheckStatus.PASSED, blacklist=CheckStatus.PASSED
)


def test_pays_when_every_check_passes() -> None:
    assert decide(_SOME_EXTRACTION, _ALL_PASSED) == Disposition.PAY


def test_does_not_pay_when_a_check_fails() -> None:
    validation = _ALL_PASSED.model_copy(update={"issuer_identity": CheckStatus.FAILED})

    assert decide(_SOME_EXTRACTION, validation) == Disposition.NOT_PAY


def test_does_not_pay_when_a_check_is_not_evaluable() -> None:
    validation = _ALL_PASSED.model_copy(update={"iban": CheckStatus.NOT_EVALUABLE})

    assert decide(_SOME_EXTRACTION, validation) == Disposition.NOT_PAY


def test_does_not_pay_when_blacklisted() -> None:
    validation = _ALL_PASSED.model_copy(update={"blacklist": CheckStatus.FAILED})

    assert decide(_SOME_EXTRACTION, validation) == Disposition.NOT_PAY


def test_does_not_pay_when_the_extraction_is_missing() -> None:
    assert decide(None, _ALL_PASSED) == Disposition.NOT_PAY
