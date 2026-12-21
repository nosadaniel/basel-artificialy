from pathlib import Path
from typing import Any

import pytest

from src.extraction import graph
from utils.models import ExtractedParty, InvoiceExtraction

_TRACK_A_RICH = InvoiceExtraction(issuer=ExtractedParty(name="Acme", uid="CHE-1"), total=100.0)
_TRACK_B_SPARSE = InvoiceExtraction(issuer=ExtractedParty(name="Acme"))


@pytest.fixture(autouse=True)
def _reset_compiled_graph_cache() -> None:
    graph._compiled_graph.cache_clear()  # pyright: ignore[reportPrivateUsage]


def _patch_tracks(
    monkeypatch: pytest.MonkeyPatch,
    *,
    images: list[bytes] | None = None,
    track_a: InvoiceExtraction | None,
    track_b: InvoiceExtraction | None,
) -> list[str]:
    """Patches image conversion and both tracks; returns the call order observed."""
    call_order: list[str] = []

    def _fake_to_page_images(_path: Path) -> list[bytes]:
        call_order.append("convert_images")
        return images if images is not None else [b"page-one"]

    def _fake_extract_track_a(_client: Any, _images: list[bytes]) -> InvoiceExtraction | None:
        call_order.append("track_a")
        return track_a

    def _fake_extract_track_b(_path: Path, _client: Any) -> InvoiceExtraction | None:
        call_order.append("track_b")
        return track_b

    monkeypatch.setattr(graph, "to_page_images", _fake_to_page_images)
    monkeypatch.setattr(graph, "extract_track_a", _fake_extract_track_a)
    monkeypatch.setattr(graph, "extract_track_b", _fake_extract_track_b)
    return call_order


def test_higher_scoring_track_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_tracks(monkeypatch, track_a=_TRACK_A_RICH, track_b=_TRACK_B_SPARSE)

    result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert result == _TRACK_A_RICH


def test_other_track_wins_when_it_scores_higher(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_tracks(monkeypatch, track_a=_TRACK_B_SPARSE, track_b=_TRACK_A_RICH)

    result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert result == _TRACK_A_RICH


def test_track_b_result_survives_when_track_a_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_tracks(monkeypatch, track_a=None, track_b=_TRACK_B_SPARSE)

    result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert result == _TRACK_B_SPARSE


def test_track_a_result_survives_when_track_b_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_tracks(monkeypatch, track_a=_TRACK_A_RICH, track_b=None)

    result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert result == _TRACK_A_RICH


def test_none_when_both_tracks_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_tracks(monkeypatch, track_a=None, track_b=None)

    result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert result is None


def test_both_tracks_run_exactly_once_each(monkeypatch: pytest.MonkeyPatch) -> None:
    call_order = _patch_tracks(monkeypatch, track_a=_TRACK_A_RICH, track_b=_TRACK_B_SPARSE)

    graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert call_order.count("track_a") == 1
    assert call_order.count("track_b") == 1
    assert call_order.count("convert_images") == 1


def test_track_b_does_not_depend_on_track_a_outcome(monkeypatch: pytest.MonkeyPatch) -> None:
    """Track B's result is unaffected by whether Track A succeeds or fails."""
    _patch_tracks(monkeypatch, track_a=None, track_b=_TRACK_B_SPARSE)
    failing_result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    graph._compiled_graph.cache_clear()  # pyright: ignore[reportPrivateUsage]
    _patch_tracks(monkeypatch, track_a=_TRACK_A_RICH, track_b=_TRACK_B_SPARSE)
    succeeding_result = graph.run_extraction_graph(Path("invoice.pdf"), client=object())  # type: ignore[arg-type]

    assert failing_result == _TRACK_B_SPARSE
    assert succeeding_result == _TRACK_A_RICH
