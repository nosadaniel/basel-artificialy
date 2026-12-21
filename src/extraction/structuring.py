import logging

from langchain_openai import ChatOpenAI

from utils.models import InvoiceExtraction

logger = logging.getLogger(__name__)

_PROMPT = (
    "Read the following invoice text and extract the fields of the given schema. Leave a "
    "field null when the text does not show it.\n\n{text}"
)
_RETRY_PROMPT = (
    "Your previous response did not match the required schema. Return only the fields of "
    "the schema, with every field present (null where the invoice does not show it), for "
    "this invoice text:\n\n{text}"
)


def structure_extraction(client: ChatOpenAI, text: str) -> InvoiceExtraction | None:
    """Turn invoice text (a raw read, OCR output, or native text) into `InvoiceExtraction`.

    Retries once with a corrective prompt if the first attempt does not parse. Returns
    `None` if the retry also fails, rather than raising, so a calling track's result for the
    invoice is `None`.
    """
    # langchain-core's `with_structured_output` stub doesn't narrow its return type to the
    # given Pydantic class, so this call and its result are Unknown to pyright regardless of
    # the `InvoiceExtraction` passed in; the `isinstance` check below is the real type guard.
    structuring_agent = client.with_structured_output(InvoiceExtraction)  # pyright: ignore

    for prompt in (_PROMPT.format(text=text), _RETRY_PROMPT.format(text=text)):
        try:
            result = structuring_agent.invoke(prompt)  # pyright: ignore
        except Exception:
            logger.warning("Structuring agent call failed on this attempt.", exc_info=True)
            continue

        if isinstance(result, InvoiceExtraction):
            return result

    return None
