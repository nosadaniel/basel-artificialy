from functools import lru_cache
from pathlib import Path
from typing import Any

import pdfplumber
from langchain_openai import ChatOpenAI

from src.extraction.images import to_page_images
from src.extraction.structuring import structure_extraction
from utils.models import InvoiceExtraction

_PDF_MAGIC = b"%PDF"


def extract_track_b(document_path: Path, client: ChatOpenAI) -> InvoiceExtraction | None:
    """Extract an invoice via Track B: a PDF's native text layer, or OCR for scans/photos."""
    text = _read_native_pdf_text(document_path) or _run_ocr(to_page_images(document_path))
    return structure_extraction(client, text)


def _read_native_pdf_text(document_path: Path) -> str | None:
    """The PDF's embedded text, or `None` if it has none (not a PDF, or a scanned one)."""
    if not document_path.read_bytes().startswith(_PDF_MAGIC):
        return None

    with pdfplumber.open(document_path) as pdf:
        pages_text = [page.extract_text() or "" for page in pdf.pages]

    text = "\n".join(pages_text).strip()
    return text or None


def _run_ocr(page_images: list[bytes]) -> str:
    """OCR every page image and concatenate the results in page order."""
    from doctr.io import DocumentFile

    model = _ocr_predictor()
    pages = DocumentFile.from_images(page_images)
    result = model(pages)
    return result.render()


@lru_cache(maxsize=1)
def _ocr_predictor() -> Any:  # doctr ships no type stubs; Any is the honest type here
    from doctr.models import ocr_predictor

    return ocr_predictor(pretrained=True)  # pyright: ignore
