"""Runs extraction, validation and decision over a directory of invoices.

    uv run python -m src.pipeline <invoice_dir> [output.csv]

Not yet exercised against a real Apertus endpoint or real invoice data (that is tasks.md's
section 10, a separate, later pass) — this wires the pieces together and is tested with
fakes only.
"""

import argparse
import logging
import sqlite3
from pathlib import Path

import pandas as pd
from langchain_openai import ChatOpenAI

from src.decision.blacklist import BlacklistLookup, SqliteBlacklistLookup
from src.decision.decide import decide
from src.decision.records import SqliteVendorLookup, VendorLookup
from src.decision.validation import CheckStatus, ValidationResult, cross_check
from src.extraction.graph import run_extraction_graph
from src.llm.client import get_apertus_client
from utils.constants import SubmissionColumn
from utils.models import Prediction

logger = logging.getLogger(__name__)

_INVOICE_EXTENSIONS = (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff")
_NOT_EVALUATED = ValidationResult(
    issuer_identity=CheckStatus.NOT_EVALUABLE,
    iban=CheckStatus.NOT_EVALUABLE,
    blacklist=CheckStatus.NOT_EVALUABLE,
)


def process_invoice(
    document_path: Path,
    client: ChatOpenAI,
    vendor_records: VendorLookup,
    blacklist: BlacklistLookup,
) -> Prediction:
    """Extract, validate and decide one invoice."""
    extraction = run_extraction_graph(document_path, client)

    if extraction is None:
        disposition = decide(None, _NOT_EVALUATED)
    else:
        disposition = decide(extraction, cross_check(extraction, vendor_records, blacklist))

    return Prediction(id=document_path.stem, extraction=extraction, disposition=disposition)


def run_pipeline(
    invoice_dir: Path,
    client: ChatOpenAI,
    vendor_records: VendorLookup,
    blacklist: BlacklistLookup,
) -> list[Prediction]:
    """Process every invoice file in `invoice_dir`, continuing past a single failure."""
    paths = sorted(
        path for path in invoice_dir.iterdir() if path.suffix.lower() in _INVOICE_EXTENSIONS
    )

    predictions: list[Prediction] = []
    for path in paths:
        try:
            predictions.append(process_invoice(path, client, vendor_records, blacklist))
        except Exception:
            logger.warning(
                "%s could not be processed; recorded as unread.", path.name, exc_info=True
            )
            predictions.append(Prediction(id=path.stem, extraction=None, disposition=None))

    return predictions


def write_submission(predictions: list[Prediction], output_path: Path) -> None:
    """Write `predictions` as the CSV `utils.metric.SubmissionReader` reads back."""
    rows = [
        {
            SubmissionColumn.ID.value: prediction.id,
            SubmissionColumn.EXTRACTION.value: (
                prediction.extraction.model_dump_json()
                if prediction.extraction is not None
                else ""
            ),
            SubmissionColumn.DISPOSITION.value: (
                prediction.disposition.value if prediction.disposition is not None else ""
            ),
        }
        for prediction in predictions
    ]
    # Every row dict has the same 3 keys in the same order, so the DataFrame's columns come
    # out right without needing `columns=`, whose type pandas-stubs doesn't accept cleanly.
    # pandas-stubs also leaves `to_csv`'s own return type partially unknown.
    pd.DataFrame(rows).to_csv(output_path, index=False)  # pyright: ignore[reportUnknownMemberType]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the invoice pipeline over a directory.")
    parser.add_argument("invoice_dir", type=Path, help="directory of invoice files")
    parser.add_argument("output", type=Path, nargs="?", default=Path("submission.csv"))
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("data/elsinore.sqlite"),
        help="the company's record dump, as downloaded by `make download-data`",
    )
    arguments = parser.parse_args()

    client = get_apertus_client()
    connection = sqlite3.connect(arguments.db)
    try:
        vendor_records = SqliteVendorLookup(connection)
        blacklist = SqliteBlacklistLookup(connection)
        predictions = run_pipeline(arguments.invoice_dir, client, vendor_records, blacklist)
    finally:
        connection.close()

    write_submission(predictions, arguments.output)


if __name__ == "__main__":
    main()
