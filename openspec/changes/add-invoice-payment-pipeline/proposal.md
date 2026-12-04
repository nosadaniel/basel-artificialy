# Change: Add invoice extraction, validation and payment-decision pipeline

## Why
Elsinore Research AG needs an automated system that reads vendor invoices (PDFs, scans and
phone photos in German, French, Italian and English) and decides `pay` or `not_pay`, scored
on Kaggle by extraction accuracy times decision balanced accuracy (`utils/metric.py`). The
repository currently only has the given scoring utilities (`utils/`) and an empty `src/`; no
extraction, validation or decision code exists yet.

## What Changes
- Add an Apertus client (`src/llm/`) that reads `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY`
  from the environment (via a local, git-ignored `.env`) and calls an OpenAI-compatible
  endpoint.
- Add an extraction module (`src/extraction/`) that turns an invoice document (generated PDF,
  scanned PDF, or phone photo) into model-ready input, prompts Apertus for the fields of
  `utils.models.InvoiceExtraction`, and parses/repairs its response against that schema.
- Add a validation/decision module (`src/decision/`) that cross-checks the extracted fields
  against the company's record dump (delivered with the competition data as a SQLite file)
  and applies a deterministic rule on top of the match results to decide `pay` or `not_pay`,
  defaulting to `not_pay` whenever a field needed for the decision cannot be verified.
- Add a pipeline entry point (`src/pipeline.py`) that runs extraction + decision over a
  directory of invoice files and writes a `submission.csv` with the columns
  `utils.constants.SubmissionColumn` expects, so it can be scored with `make score`.
- No changes to `utils/`: the scoring code is given to every team, not ours to change.

## Impact
- Affected specs (new capabilities): `invoice-extraction`, `payment-decision`,
  `submission-pipeline`
- Affected code: new modules under `src/` only; `utils/` untouched
- New dependencies anticipated: an OpenAI-compatible client (e.g. `openai`), `python-dotenv`
  for `.env` loading, and a PDF/image handling library once the multimodal-vs-OCR question in
  `design.md` is resolved — exact packages added with `uv add` during implementation
- Out of scope for this change: fine-tuning or post-training Apertus; the technical report,
  demo video and pitch deck deliverables; and actually downloading the competition data (a
  Kaggle token is already in `.env`, so this is no longer blocked on credentials — this
  change still builds the pipeline against the published schema in `utils/models.py`, and
  task 6 covers running the download and validating against real data)
