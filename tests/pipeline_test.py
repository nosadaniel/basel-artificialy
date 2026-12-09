from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from src import pipeline
from src.decision.blacklist import BlacklistEntry
from src.decision.records import VendorRecord
from utils.constants import Disposition
from utils.metric import SubmissionReader
from utils.models import ExtractedParty, ExtractedPayment, InvoiceExtraction, Prediction

_VENDOR = VendorRecord(name="Acme AG", uid="CHE-123", iban="CH9300762011623852957")


class _FakeRecords:
    def find_by_uid(self, uid: str) -> VendorRecord | None:
        return _VENDOR if uid == _VENDOR.uid else None

    def find_by_name(self, name: str) -> VendorRecord | None:
        return _VENDOR if name == _VENDOR.name else None


class _FakeBlacklist:
    def __init__(self, entries: list[BlacklistEntry] | None = None) -> None:
        self._entries = entries or []

    def find(
        self, uid: str | None, iban: str | None, name: str | None
    ) -> BlacklistEntry | None:
        return next(
            (
                entry
                for entry in self._entries
                if uid == entry.uid or iban == entry.iban or name == entry.name
            ),
            None,
        )


def _extraction(iban: str | None = _VENDOR.iban) -> InvoiceExtraction:
    return InvoiceExtraction(
        issuer=ExtractedParty(name=_VENDOR.name, uid=_VENDOR.uid),
        payment=ExtractedPayment(iban=iban),
        total=100.0,
    )


def test_process_invoice_pays_when_extraction_matches_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pipeline, "run_extraction_graph", lambda _path, _client: _extraction())

    prediction = pipeline.process_invoice(
        tmp_path / "doc.pdf",
        client=object(),  # type: ignore[arg-type]
        vendor_records=_FakeRecords(),
        blacklist=_FakeBlacklist(),
    )

    assert prediction.disposition == Disposition.PAY
    assert prediction.extraction is not None


def test_process_invoice_does_not_pay_on_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        pipeline,
        "run_extraction_graph",
        lambda _path, _client: _extraction(iban="CH0000000000000000000"),
    )

    prediction = pipeline.process_invoice(
        tmp_path / "doc.pdf",
        client=object(),  # type: ignore[arg-type]
        vendor_records=_FakeRecords(),
        blacklist=_FakeBlacklist(),
    )

    assert prediction.disposition == Disposition.NOT_PAY


def test_process_invoice_does_not_pay_when_blacklisted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pipeline, "run_extraction_graph", lambda _path, _client: _extraction())
    entry = BlacklistEntry(name=_VENDOR.name, uid=_VENDOR.uid, iban=_VENDOR.iban, reason="fraud")

    prediction = pipeline.process_invoice(
        tmp_path / "doc.pdf",
        client=object(),  # type: ignore[arg-type]
        vendor_records=_FakeRecords(),
        blacklist=_FakeBlacklist([entry]),
    )

    assert prediction.disposition == Disposition.NOT_PAY


def test_process_invoice_does_not_pay_without_an_extraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pipeline, "run_extraction_graph", lambda _path, _client: None)

    prediction = pipeline.process_invoice(
        tmp_path / "doc.pdf",
        client=object(),  # type: ignore[arg-type]
        vendor_records=_FakeRecords(),
        blacklist=_FakeBlacklist(),
    )

    assert prediction.extraction is None
    assert prediction.disposition == Disposition.NOT_PAY


def test_run_pipeline_continues_past_one_invoice_failing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "good.pdf").write_bytes(b"%PDF")
    (tmp_path / "bad.pdf").write_bytes(b"%PDF")

    def _fake_graph(path: Path, _client: Any) -> InvoiceExtraction | None:
        if path.stem == "bad":
            raise RuntimeError("boom")
        return _extraction()

    monkeypatch.setattr(pipeline, "run_extraction_graph", _fake_graph)

    predictions = pipeline.run_pipeline(
        tmp_path,
        client=object(),  # type: ignore[arg-type]
        vendor_records=_FakeRecords(),
        blacklist=_FakeBlacklist(),
    )

    by_id = {prediction.id: prediction for prediction in predictions}
    assert by_id["good"].disposition == Disposition.PAY
    assert by_id["bad"].extraction is None
    assert by_id["bad"].disposition is None


def test_write_submission_round_trips_through_submission_reader(tmp_path: Path) -> None:
    predictions = [
        Prediction(id="pay-me", extraction=_extraction(), disposition=Disposition.PAY),
        Prediction(id="unread", extraction=None, disposition=None),
    ]
    output = tmp_path / "submission.csv"

    pipeline.write_submission(predictions, output)

    table = pd.read_csv(output, dtype=str, keep_default_na=False)
    read_back = SubmissionReader.read_predictions(table)

    assert read_back == predictions
