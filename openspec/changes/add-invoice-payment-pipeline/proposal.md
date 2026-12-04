# Change: Add invoice extraction, validation and payment-decision pipeline

## Why
Elsinore Research AG needs an automated system that reads vendor invoices (PDFs, scans and
phone photos in German, French, Italian and English) and decides `pay` or `not_pay`, scored
on Kaggle by extraction accuracy times decision balanced accuracy (`utils/metric.py`). The
repository currently only has the given scoring utilities (`utils/`) and an empty `src/`; no
extraction, validation or decision code exists yet.

## What Changes
- Add an Apertus client (`src/llm/`) using LangChain's `ChatOpenAI` (`langchain-openai`),
  which reads `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` from the environment (via a
  local, git-ignored `.env`) — Keera/the CSCS gateway speaks the OpenAI API standard, so
  `ChatOpenAI` works as a drop-in client, supporting both text and multimodal (image) calls.
- Add an extraction module (`src/extraction/`) orchestrated as a **LangGraph** graph that
  runs **two independent tracks** per invoice and lets a third step pick the winner:
  - **Track A (agentic, multimodal):** every invoice is converted to page image(s); a first
    LLM agent (node) reads the image(s) and produces a raw read (a summary of what it sees
    and which fields matter); a second LLM agent — the shared structuring agent (node) —
    turns that raw read into `utils.models.InvoiceExtraction` via
    `ChatOpenAI.with_structured_output`, with a bounded retry expressed as a graph edge.
  - **Track B (OCR-based):** a generated PDF's text layer is read natively; a scanned PDF or
    phone photo is read with OCR; either way the text is handed to the same shared
    structuring agent node.
  - **Arbitration (node):** for each invoice, the whole extraction of whichever track has
    more business-required fields present and non-null wins outright — never a
    field-by-field merge of the two.
  `src/decision/` and `src/pipeline.py` stay plain Python, calling the graph as one step —
  LangGraph's scope is the extraction workflow only.
- Add a validation/decision module (`src/decision/`) that cross-checks the winning extraction
  against the company's record dump (delivered with the competition data as a SQLite file)
  and applies a deterministic rule on top of the match results to decide `pay` or `not_pay`,
  defaulting to `not_pay` whenever a field needed for the decision cannot be verified.
- Add a pipeline entry point (`src/pipeline.py`) that invokes the extraction graph and runs
  decision over a directory of invoice files, writing a `submission.csv` with the columns
  `utils.constants.SubmissionColumn` expects, so it can be scored with `make score`.
- No changes to `utils/`: the scoring code is given to every team, not ours to change.

## Impact
- Affected specs (new capabilities): `invoice-extraction`, `extraction-arbitration`,
  `payment-decision`, `submission-pipeline`
- Affected code: new modules under `src/` only; `utils/` untouched
- New dependencies anticipated: `langchain-core` and `langchain-openai` (the Apertus
  client), `langgraph` (extraction orchestration), `python-dotenv` for `.env` loading,
  `pdfplumber` (native PDF text), `pypdfium2` (PDF page → image rendering), and
  `python-doctr` (OCR for scans/photos) — exact packages added with `uv add` during
  implementation; see `design.md` for the OCR-library research and the LangGraph
  orchestration decision behind this choice
- Out of scope for this change: fine-tuning or post-training Apertus; the technical report,
  demo video and pitch deck deliverables; and actually downloading the competition data (a
  Kaggle token is already in `.env`, so this is no longer blocked on credentials — this
  change still builds the pipeline against the published schema in `utils/models.py`, and
  task 10 covers running the download and validating against real data)
