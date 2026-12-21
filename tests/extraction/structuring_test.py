from typing import Any

from src.extraction.structuring import structure_extraction
from utils.models import InvoiceExtraction

_VALID_EXTRACTION = InvoiceExtraction(number="00015")


class _FakeRunnable:
    def __init__(self, responses: list[Any]) -> None:
        self._responses = list(responses)

    def invoke(self, _prompt: str) -> Any:
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class _FakeClient:
    def __init__(self, responses: list[Any]) -> None:
        self._responses = responses

    def with_structured_output(self, _schema: type) -> _FakeRunnable:
        return _FakeRunnable(self._responses)


def test_returns_the_result_on_the_first_successful_attempt() -> None:
    client = _FakeClient([_VALID_EXTRACTION])

    result = structure_extraction(client, "some invoice text")  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION


def test_retries_once_then_succeeds() -> None:
    client = _FakeClient([ValueError("bad response"), _VALID_EXTRACTION])

    result = structure_extraction(client, "some invoice text")  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION


def test_returns_none_when_both_attempts_fail() -> None:
    client = _FakeClient([ValueError("bad response"), ValueError("still bad")])

    result = structure_extraction(client, "some invoice text")  # type: ignore[arg-type]

    assert result is None


def test_returns_none_when_both_attempts_return_the_wrong_type() -> None:
    client = _FakeClient([{"not": "an InvoiceExtraction"}, {"still": "not one"}])

    result = structure_extraction(client, "some invoice text")  # type: ignore[arg-type]

    assert result is None
