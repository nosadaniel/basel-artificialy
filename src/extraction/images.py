from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium

_PDF_MAGIC = b"%PDF"


def to_page_images(path: Path) -> list[bytes]:
    """Convert an invoice document to its page images.

    A PDF (generated or scanned) is rendered page by page to PNG-encoded images. A photo is
    returned unchanged, as the single page it already is.
    """
    data = path.read_bytes()

    if not data.startswith(_PDF_MAGIC):
        return [data]

    document = pdfium.PdfDocument(data)
    try:
        return [_render_page_to_png(page) for page in document]
    finally:
        document.close()


def _render_page_to_png(page: pdfium.PdfPage) -> bytes:
    """Render one PDF page to PNG bytes.

    pypdfium2 ships no type stubs, so pyright sees its return types as Unknown; this is the
    one place that boundary is crossed, suppressed rule by rule rather than at the module.
    """
    bitmap = page.render()  # pyright: ignore
    try:
        buffer = BytesIO()
        image = bitmap.to_pil()  # pyright: ignore
        image.save(buffer, format="PNG")  # pyright: ignore
        return buffer.getvalue()
    finally:
        bitmap.close()  # pyright: ignore
        page.close()
