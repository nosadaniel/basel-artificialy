## Context
- Hackathon challenge ("To Pay, or Not to Pay"): build an on-prem pipeline that reads vendor
  invoices (4 languages, 3 capture qualities: generated PDF, scan, phone photo) and decides
  `pay`/`not_pay`. Must run on Apertus (v1.5 8B/70B) because the data is sensitive and
  multilingual.
- The competition data (400 train invoices with answers, 200 test invoices, and a SQLite dump
  of "the company's records") is not downloaded in this environment yet, though a Kaggle
  token (`KAGGLE_API_TOKEN`) is now present in the local `.env`, so `make download-data`
  (task 10.1) is no longer blocked on obtaining credentials — only on actually running it. Its
  exact schema — the tables and columns of the db dump — is unknown until that download
  happens. This change is designed against the documented extraction schema
  (`utils/models.py`) and a to-be-confirmed db schema.
- Apertus access is an OpenAI-compatible hosted endpoint (e.g. the CSCS / Keera Gateway),
  configured via `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY`, now present in a local `.env`
  (git-ignored by the template's `.gitignore`), so the endpoint is reachable once the client
  is implemented.
- Scoring (`utils/metric.py`) rewards per-field extraction accuracy judged against the
  printed values (never corrected) and the balanced accuracy of the `pay`/`not_pay` decision;
  the leaderboard score is their product, so a system that reads well but decides poorly (or
  vice versa) only gets half credit.

## Goals / Non-Goals
- Goals:
  - End-to-end, reproducible run: a directory of invoice files in, `submission.csv` out, no
    manual step in between.
  - Extraction conforms to `InvoiceExtraction`/`Prediction` so `utils.score` can score it
    unmodified.
  - Decision logic is deterministic and inspectable on top of the LLM-extracted fields, per
    the challenge's own framing: a real AP system needs "deterministic and verifiable
    processes" layered on what the LLM reads.
  - Works across the 4 languages and 3 capture qualities without language-specific branches
    in the business logic — the prompt and schema carry that burden, not `src/decision/`.
  - Two independent extraction methods per invoice (an LLM agentic workflow and an
    OCR-based workflow), so the pipeline is not betting everything on one read of the
    document, and the actual winner can be measured once train data is available.
- Non-Goals:
  - This change does not fine-tune or post-train Apertus.
  - This change does not implement the technical report, demo video or pitch deck
    deliverables.
  - This change does not pin down the exact fraud/error signals behind train's refusals —
    "the reason is for the teams to find" — it delivers the pipeline shape and a first,
    conservative decision rule; tuning that rule from real data is tracked as task 10.5, a
    follow-up rather than a blocker.

## Decisions
- Decision: Access Apertus through LangChain's `ChatOpenAI` (`langchain-openai`) against
  `LLM_BASE_URL`, keyed by `LLM_API_KEY`, with model name `LLM_NAME`, all read from the
  environment; no endpoint URL or model name is hardcoded in `src/`. Keera/the CSCS gateway
  speaks the OpenAI API standard, so `ChatOpenAI` works as a drop-in client without a custom
  HTTP wrapper.
  - Alternatives considered: running Apertus locally (e.g. via vLLM). Rejected for this
    change because a hosted OpenAI-compatible endpoint is already the plan; self-hosting is a
    bigger lift than the hackathon window justifies unless the hosted endpoint proves
    unavailable. A hand-rolled OpenAI-compatible HTTP client (the original plan before this
    decision) was also considered and dropped once the orchestration decision below made
    LangChain's client and its structured-output helper directly useful.
- Decision: Orchestrate the whole extraction workflow — Track A's two stages, Track B's
  text-acquisition-then-structuring, and arbitration — as a single **LangGraph** graph in
  `src/extraction/`, rather than hand-wired plain-Python function calls. A shared state
  (the document, its page image(s), Track A's raw read, Track B's acquired text, each
  track's `InvoiceExtraction`, the arbitration winner) flows through nodes for: image
  conversion → {Track A raw-read → structuring} and {Track B text-acquisition →
  structuring} in parallel → arbitration. The structuring node uses
  `ChatOpenAI.with_structured_output(InvoiceExtraction)` instead of a hand-built JSON-Schema
  prompt plus manual `model_validate_json` parsing; the one-retry-on-failure requirement is a
  conditional edge back to the structuring node, bounded to exactly one retry.
  - Alternatives considered: keeping the orchestration as plain Python functions calling a
    hand-rolled client (the original plan). This is the simpler option per the project's own
    "avoid frameworks without clear justification" guidance, and was the default until this
    decision — adopted instead because the flow (two LLM calls in Track A, a bounded retry
    loop, two tracks run then compared by a third step) is exactly the explicit, inspectable
    state machine LangGraph is built to express, and because `with_structured_output` removes
    real hand-rolled parsing/retry code. Trade-off accepted: two new dependencies
    (`langchain-core`/`langchain-openai`, `langgraph`) and a framework's worth of new concepts
    (state, nodes, edges) for the team to learn mid-hackathon. Nothing about this choice
    changes the public contracts in `invoice-extraction`/`extraction-arbitration`'s
    requirements — a node is just a wrapped Python function, so falling back to plain
    wiring later remains possible without a spec change if the abstraction doesn't pay off.
- Decision: Extraction runs two independent tracks per invoice, then a selection step picks
  one whole winner (see `extraction-arbitration`):
  - **Track A (agentic, multimodal).** Every invoice is first converted to page image(s) —
    PDF pages rendered to images, a phone photo used as-is — because the Apertus deployment
    behind `LLM_BASE_URL` supports multimodal input and the user has confirmed non-image
    invoices must be converted before being sent. A first LLM agent reads the image(s) and
    produces a raw read: a free-text summary of what it sees and which fields matter and
    where. A second LLM agent — the **shared structuring agent** — turns that raw read into
    `InvoiceExtraction` via `InvoiceExtraction.model_json_schema()`, parsed with
    `model_validate_json` and one corrective retry on `ValidationError` before giving up.
  - **Track B (OCR-based).** A generated PDF's embedded text layer is read natively (no OCR
    needed); a scanned PDF or phone photo is read with an OCR library instead (see the OCR
    library decision below). Either way, the resulting text is handed to the **same shared
    structuring agent** Track A uses in its second stage, not a separate parser — so the only
    difference between the tracks is how the text was acquired, not how it is turned into
    JSON.
  - Alternatives considered: a single-method pipeline (either agentic-only or OCR-only).
    Rejected because the challenge data mixes capture qualities the two methods are likely to
    handle differently (a multimodal LLM may read a clean generated PDF and a noisy phone
    photo with very different reliability than OCR does), and running both lets the selection
    step and, later, real train-data measurement (task 10.4) show which actually wins instead
    of assuming it upfront.
- Decision: OCR library for Track B is **docTR** (Mindee, Apache-2.0) — purpose-built for
  business documents, solid German/French/Italian/English coverage, CPU-viable. **PaddleOCR**
  (Apache-2.0) is the close second, worth an A/B comparison once train data is available: it
  benchmarks higher on raw accuracy and ships a real table/layout-structure module
  (PP-StructureV2), useful for invoice line-item tables, at the cost of a fussier install.
  Native text extraction for generated PDFs uses **pdfplumber** (MIT) rather than PyMuPDF,
  whose AGPL-3.0 license doesn't fit an open-sourced submission. Page-to-image rendering (for
  Track A, and for any PDF Track B needs as an image) uses **pypdfium2** (BSD/Apache-2.0,
  no system dependency) rather than `pdf2image` (needs the system `poppler` binary).
  - Alternatives considered: Tesseract (mature, Apache-2.0, but weak on noisy phone photos
    without manual preprocessing and no real layout model) and EasyOCR (broad language
    support but slowing maintenance, no layout model). Surya was excluded: its license
    requires a paid commercial tier above a revenue threshold, which doesn't fit a project
    required to be open-sourced. Cloud OCR APIs (Textract, Google Vision, Azure Document
    Intelligence) are excluded outright — the challenge requires the solution to run
    on-prem/offline, and these are not.
- Decision: Validation treats the SQLite dump as a reference of known-good vendor records
  (e.g. name, UID, IBAN); a mismatch between an extracted field and the vendor's record of it
  is a signal fed into the decision, never an auto-correction of the extraction — the
  extraction score is judged against what the invoice prints, so `src/decision/` must read
  from the extraction, not write to it.
- Decision: The decision rule starts conservative: `not_pay` unless the extraction is
  complete enough to validate and every applicable check passes. In this domain, paying
  something that should have been held is worse than holding something that was fine; this is
  a v1 rule, expected to move once train data is available.
- Decision: Between Track A and Track B, the whole extraction of whichever track has more of
  a fixed, business-required field set present and non-null wins outright for that invoice —
  no field-by-field merge of the two. A merge was considered and rejected: stitching fields
  from two independent reads of the same document can silently combine a vendor name from one
  track with an IBAN from the other, producing a self-inconsistent extraction that passed no
  single read end-to-end. On a tie, Track A (agentic) wins by default, since it has access to
  the original image and more context than Track B's often-lossier text; this default is a
  v1 guess, expected to be revisited once train-data measurement (task 10.4) shows which track
  is actually stronger where.

## Risks / Trade-offs
- Unknown db-dump schema until data download → the validation module's queries are written
  against an assumed shape (issuer identity + IBAN lookups), documented as an assumption to
  revisit in task 8.1 once `data/*.sqlite` is inspected.
- Hosted endpoint availability/rate limits are still untested in practice (credentials exist
  in `.env`, but no call has been made yet) → the LLM client must fail loudly rather than
  silently guess, so a batch run's failures are visible and the affected invoices retriable.
- Two tracks plus two LLM calls (raw-read, structuring) per Track A invoice means roughly
  triple the LLM calls of a single-method pipeline → higher latency and cost per invoice over
  600 invoices (400 train + 200 test); acceptable for a hackathon, but worth remembering if
  rate limits or wall-clock time become a problem — the per-track interfaces make it easy to
  drop a track later if it's not paying for itself.
- docTR/PaddleOCR are new dependencies with real install weight (torch/paddle backends) →
  confirm they install cleanly via `uv add` on the judges'/teammates' machines before relying
  on them; keep the native-text path (pdfplumber) as a lighter-weight fallback that needs no
  OCR dependency for generated PDFs.
- LangGraph/LangChain add dependency weight and new concepts (state, nodes, edges,
  `with_structured_output`) on top of an already tight hackathon timeline → mitigated by
  keeping every node a thin wrapper around a plain function, so the underlying logic stays
  testable and portable back to plain Python if the graph abstraction gets in the way; not
  wiring `src/decision/` or `src/pipeline.py` into the graph limits the blast radius of this
  choice to `src/extraction/`.
- `ChatOpenAI.with_structured_output`'s behavior depends on what the Apertus deployment
  behind `LLM_BASE_URL` actually supports (native tool-calling/JSON mode vs. LangChain's
  prompt-based fallback) → unconfirmed until task 2's client is exercised against the real
  endpoint; if the native path isn't supported, the fallback is slightly less reliable but
  the one-retry conditional edge (task 4.2) still bounds the failure mode.

## Migration Plan
Net new code; nothing existing to migrate. Rollout: implement against the schema (both
tracks, shared structuring agent, arbitration) → run `make download-data` → smoke-test on a
handful of train invoices → run the full pipeline on a train/holdout split (`test.csv` has no
public ground truth, so the labeled 400 of `train.csv` are split in two for honest scoring
instead) → `make score` on each half → compare Track A vs Track B's actual win rate and
consider dropping or re-weighting one → fix only what the diagnostic half's scores show is
clearly broken in the decision rule, confirmed on the held-out half → run the full pipeline
on `test.csv` for a final coverage/robustness check (no submission — the competition's
submission window has closed).

## Open Questions
- Does Apertus's multimodal input handle the full range of scan/photo quality in the dataset
  well, or does Track A need image preprocessing (deskew, contrast, downscaling) before
  sending? Answerable once task 5's agentic agent is implemented and run against real sample
  invoices.
- Is PaddleOCR worth the heavier install for its table/layout structure module, or does
  docTR's plain OCR feed the shared structuring agent well enough on its own? To be judged
  empirically against train data (task 10.4), not decided upfront.
- What tables and columns does the company's SQLite dump actually expose? Confirm once
  `make download-data` is run (task 10.1) and task 8.1 inspects the result.
- What are the real fraud/error signals among train's refused invoices? To be discovered by
  data analysis once train is downloaded; expected to update the decision rule as a follow-up
  change rather than block this one.
- Is the Track A/Track B tie-break default (prefer Track A) actually right, or does train data
  show Track B wins more often on a specific capture quality? Revisit in task 10.4.
