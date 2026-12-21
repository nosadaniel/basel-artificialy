from pathlib import Path
from typing import Any, ClassVar, Self

import pytest

from src.extraction import track_b
from utils.models import InvoiceExtraction

_VALID_EXTRACTION = InvoiceExtraction(number="00015")
_PDF_MAGIC = b"%PDF-1.4\n"


@pytest.fixture
def captured_text(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Patches `structure_extraction` to record the text it was called with."""
    calls: list[str] = []

    def _fake_structure_extraction(_client: Any, text: str) -> InvoiceExtraction:
        calls.append(text)
        return _VALID_EXTRACTION

    monkeypatch.setattr(track_b, "structure_extraction", _fake_structure_extraction)
    return calls


def test_generated_pdf_uses_native_text_not_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, captured_text: list[str]
) -> None:
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(_PDF_MAGIC)

    monkeypatch.setattr(track_b, "_read_native_pdf_text", lambda _path: "native invoice text")
    monkeypatch.setattr(
        track_b, "_run_ocr", lambda _images: pytest.fail("OCR must not run for native text")
    )

    result = track_b.extract_track_b(pdf_path, client=object())  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION
    assert captured_text == ["native invoice text"]


def test_scanned_pdf_or_photo_falls_back_to_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, captured_text: list[str]
) -> None:
    photo_path = tmp_path / "invoice.jpg"
    photo_path.write_bytes(b"not a pdf, a photo")

    monkeypatch.setattr(track_b, "to_page_images", lambda _path: [b"page-one-bytes"])
    monkeypatch.setattr(track_b, "_run_ocr", lambda images: f"ocr text for {len(images)} page(s)")

    result = track_b.extract_track_b(photo_path, client=object())  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION
    assert captured_text == ["ocr text for 1 page(s)"]


def test_scanned_pdf_with_no_real_text_layer_falls_back_to_ocr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, captured_text: list[str]
) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    pdf_path.write_bytes(_PDF_MAGIC)

    monkeypatch.setattr(track_b, "_read_native_pdf_text", lambda _path: None)
    monkeypatch.setattr(track_b, "to_page_images", lambda _path: [b"page-bytes"])
    monkeypatch.setattr(track_b, "_run_ocr", lambda _images: "ocr text from the scan")

    result = track_b.extract_track_b(pdf_path, client=object())  # type: ignore[arg-type]

    assert result == _VALID_EXTRACTION
    assert captured_text == ["ocr text from the scan"]


@pytest.mark.parametrize("blank_text", ["", "   \n\t  "])
def test_native_pdf_text_treats_blank_output_as_no_text_layer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, blank_text: str
) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    pdf_path.write_bytes(_PDF_MAGIC)

    class _FakePage:
        def extract_text(self) -> str:
            return blank_text

    class _FakePdf:
        pages: ClassVar[list[_FakePage]] = [_FakePage()]

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    monkeypatch.setattr(track_b.pdfplumber, "open", lambda _path: _FakePdf())

    assert track_b._read_native_pdf_text(pdf_path) is None


def test_native_pdf_text_returns_the_extracted_text_when_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_path = tmp_path / "invoice.pdf"
    pdf_path.write_bytes(_PDF_MAGIC)

    class _FakePage:
        def extract_text(self) -> str:
            return "Invoice No. 00015"

    class _FakePdf:
        pages: ClassVar[list[_FakePage]] = [_FakePage()]

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    monkeypatch.setattr(track_b.pdfplumber, "open", lambda _path: _FakePdf())

    assert track_b._read_native_pdf_text(pdf_path) == "Invoice No. 00015"


def test_non_pdf_file_has_no_native_text(tmp_path: Path) -> None:
    photo_path = tmp_path / "invoice.jpg"
    photo_path.write_bytes(b"not a pdf")

    assert track_b._read_native_pdf_text(photo_path) is None
