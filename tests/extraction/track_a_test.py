from typing import Any

from langchain_core.messages import AIMessage

from src.extraction.track_a import extract_track_a, raw_read
from utils.models import InvoiceExtraction

_VALID_EXTRACTION = InvoiceExtraction(number="00015")
_PAGE_IMAGE = b"not-a-real-png"


class _FakeStructuringRunnable:
    def __init__(self, responses: list[Any]) -> None:
        self._responses = list(responses)
        self.prompts: list[str] = []

    def invoke(self, prompt: str) -> Any:
        self.prompts.append(prompt)
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class _FakeClient:
    def __init__(self, raw_read_text: str, structured_responses: list[Any]) -> None:
        self._raw_read_text = raw_read_text
        self.structuring_runnable = _FakeStructuringRunnable(structured_responses)
        self.invoked_messages: list[Any] = []

    def invoke(self, messages: Any) -> AIMessage:
        self.invoked_messages.append(messages)
        return AIMessage(content=self._raw_read_text)

    def with_structured_output(self, _schema: type) -> _FakeStructuringRunnable:
        return self.structuring_runnable


def test_raw_read_sends_text_and_image_content_and_returns_text() -> None:
    client = _FakeClient("a vendor invoice, total CHF 100", [])

    text = raw_read(client, [_PAGE_IMAGE])  # type: ignore[arg-type]

    assert text == "a vendor invoice, total CHF 100"
    [messages] = client.invoked_messages
    [sent_message] = messages
    content_types = {part["type"] for part in sent_message.content}
    assert content_types == {"text", "image_url"}


def test_extract_track_a_feeds_the_raw_read_text_into_structuring() -> None:
    client = _FakeClient("a vendor invoice, total CHF 100", [_VALID_EXTRACTION])

    result = extract_track_a(client, [_PAGE_IMAGE])  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION
    [structuring_prompt] = client.structuring_runnable.prompts
    assert "a vendor invoice, total CHF 100" in structuring_prompt


def test_extract_track_a_returns_none_when_structuring_fails() -> None:
    client = _FakeClient(
        "a vendor invoice", [ValueError("bad response"), ValueError("still bad")]
    )

    result = extract_track_a(client, [_PAGE_IMAGE])  # type: ignore[arg-type]

    assert result is None
