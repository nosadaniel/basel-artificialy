import base64

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from utils.models import InvoiceExtraction

from .structuring import structure_extraction

_RAW_READ_PROMPT = (
    "You are reading a vendor invoice. Describe what you see: the vendor's name and "
    "address, the invoice number, issue and due dates, the currency, the subtotal and "
    "total, and the payment details (IBAN and payment reference). Note where each field "
    "appears on the page, and flag anything ambiguous, handwritten, or hard to read."
)


def raw_read(client: ChatOpenAI, images: list[bytes]) -> str:
    """Ask Apertus to describe an invoice's page image(s) and which fields matter.

    Args:
        client: The shared Apertus chat client.
        images: PNG-encoded page images, from `extraction.images.to_page_images`.

    Returns:
        A free-text summary; not yet validated against any schema.
    """
    content: list[str | dict[str, object]] = [{"type": "text", "text": _RAW_READ_PROMPT}]
    for image in images:
        encoded = base64.b64encode(image).decode("ascii")
        content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}}
        )

    response = client.invoke([HumanMessage(content=content)])
    return _content_to_text(response.content)


def extract_track_a(client: ChatOpenAI, images: list[bytes]) -> InvoiceExtraction | None:
    """Track A: a multimodal raw read, then the shared structuring agent.

    The structuring agent receives the raw read's text, never the original image.
    """
    text = raw_read(client, images)
    return structure_extraction(client, text)


def _content_to_text(content: str | list[str | dict[object, object]]) -> str:
    """Flatten a LangChain message's content into plain text."""
    if isinstance(content, str):
        return content

    parts: list[str] = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part.get("text"), str):
            parts.append(str(part["text"]))
    return "".join(parts)
