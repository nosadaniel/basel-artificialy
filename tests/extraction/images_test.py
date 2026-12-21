from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
import pytest
from PIL import Image

from src.extraction.images import to_page_images


def _write_fixture_pdf(path: Path, page_count: int) -> None:
    document = pdfium.PdfDocument.new()
    for _ in range(page_count):
        document.new_page(72, 72)

    buffer = BytesIO()
    document.save(buffer)
    document.close()
    path.write_bytes(buffer.getvalue())


def _write_fixture_photo(path: Path) -> None:
    image = Image.new("RGB", (16, 16), color="white")
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    path.write_bytes(buffer.getvalue())


def test_renders_every_page_of_a_pdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "invoice.pdf"
    _write_fixture_pdf(pdf_path, page_count=3)

    pages = to_page_images(pdf_path)

    assert len(pages) == 3
    for page in pages:
        assert Image.open(BytesIO(page)).format == "PNG"


def test_passes_a_photo_through_unchanged(tmp_path: Path) -> None:
    photo_path = tmp_path / "invoice.jpg"
    _write_fixture_photo(photo_path)

    pages = to_page_images(photo_path)

    assert pages == [photo_path.read_bytes()]


@pytest.mark.parametrize("page_count", [1, 2])
def test_pdf_page_count_matches_rendered_image_count(tmp_path: Path, page_count: int) -> None:
    pdf_path = tmp_path / "invoice.pdf"
    _write_fixture_pdf(pdf_path, page_count=page_count)

    assert len(to_page_images(pdf_path)) == page_count
