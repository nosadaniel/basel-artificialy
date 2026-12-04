from functools import lru_cache
from pathlib import Path
from typing import Any, TypedDict

from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from utils.models import InvoiceExtraction

from .arbitration import select_extraction
from .images import to_page_images
from .track_a import extract_track_a
from .track_b import extract_track_b


class ExtractionState(TypedDict):
    """The state threaded through the extraction graph for one invoice."""

    document_path: Path
    client: ChatOpenAI
    images: list[bytes]
    track_a_result: InvoiceExtraction | None
    track_b_result: InvoiceExtraction | None
    winner: InvoiceExtraction | None


def _convert_images(state: ExtractionState) -> dict[str, list[bytes]]:
    return {"images": to_page_images(state["document_path"])}


def _run_track_a(state: ExtractionState) -> dict[str, InvoiceExtraction | None]:
    return {"track_a_result": extract_track_a(state["client"], state["images"])}


def _run_track_b(state: ExtractionState) -> dict[str, InvoiceExtraction | None]:
    return {"track_b_result": extract_track_b(state["document_path"], state["client"])}


def _run_arbitration(state: ExtractionState) -> dict[str, InvoiceExtraction | None]:
    winner = select_extraction(state["track_a_result"], state["track_b_result"])
    return {"winner": winner}


@lru_cache(maxsize=1)
def _compiled_graph() -> Any:  # langgraph ships no stubs; Any is the honest type here
    graph = StateGraph(ExtractionState)
    graph.add_node("convert_images", _convert_images)  # pyright: ignore
    graph.add_node("track_a", _run_track_a)  # pyright: ignore
    graph.add_node("track_b", _run_track_b)  # pyright: ignore
    graph.add_node("arbitration", _run_arbitration)  # pyright: ignore

    graph.add_edge(START, "convert_images")
    graph.add_edge("convert_images", "track_a")
    graph.add_edge("convert_images", "track_b")
    graph.add_edge("track_a", "arbitration")
    graph.add_edge("track_b", "arbitration")
    graph.add_edge("arbitration", END)

    return graph.compile()  # pyright: ignore


def run_extraction_graph(document_path: Path, client: ChatOpenAI) -> InvoiceExtraction | None:
    """Run both extraction tracks for one invoice and return the arbitration winner.

    Track A and Track B run as parallel branches from `convert_images`, so both must
    complete before arbitration runs.
    """
    result = _compiled_graph().invoke(  # pyright: ignore
        ExtractionState(
            document_path=document_path,
            client=client,
            images=[],
            track_a_result=None,
            track_b_result=None,
            winner=None,
        )
    )
    return result["winner"]
