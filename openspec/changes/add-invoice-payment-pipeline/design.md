## Context
- Hackathon challenge ("To Pay, or Not to Pay"): build an on-prem pipeline that reads vendor
  invoices (4 languages, 3 capture qualities: generated PDF, scan, phone photo) and decides
  `pay`/`not_pay`. Must run on Apertus (v1.5 8B/70B) because the data is sensitive and
  multilingual.
- The competition data (400 train invoices with answers, 200 test invoices, and a SQLite dump
  of "the company's records") is not downloaded in this environment yet, though a Kaggle
  token (`KAGGLE_API_TOKEN`) is now present in the local `.env`, so `make download-data`
  (task 6.1) is no longer blocked on obtaining credentials — only on actually running it. Its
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
- Non-Goals:
  - This change does not fine-tune or post-train Apertus.
  - This change does not implement the technical report, demo video or pitch deck
    deliverables.
  - This change does not pin down the exact fraud/error signals behind train's refusals —
    "the reason is for the teams to find" — it delivers the pipeline shape and a first,
    conservative decision rule; tuning that rule from real data is tracked as task 6.4, a
    follow-up rather than a blocker.

## Decisions
- Decision: Access Apertus through an OpenAI-compatible client against `LLM_BASE_URL`, keyed
  by `LLM_API_KEY`, with model name `LLM_NAME`, all read from the environment; no endpoint URL
  or model name is hardcoded in `src/`.
  - Alternatives considered: running Apertus locally (e.g. via vLLM). Rejected for this
    change because a hosted OpenAI-compatible endpoint is already the plan; self-hosting is a
    bigger lift than the hackathon window justifies unless the hosted endpoint proves
    unavailable.
- Decision: Extraction asks the model for one JSON object per invoice matching
  `InvoiceExtraction.model_json_schema()` (native structured output / JSON mode if the
  endpoint supports it, else a strict "return only this JSON shape" prompt), parsed with
  `InvoiceExtraction.model_validate_json` and one corrective retry on `ValidationError` before
  giving up on that invoice — rather than freeform text plus a hand-rolled parser.
  - Alternatives considered: a two-stage OCR-then-extract pipeline (OCR text → LLM) versus
    direct multimodal (image → LLM) for scans and photos. Left open (see Open Questions)
    until the deployment's multimodal support over `LLM_BASE_URL` is confirmed. The
    extraction module exposes a `DocumentReader` interface producing model-ready content so
    either backend can be swapped without touching prompt-building or decision logic.
- Decision: Validation treats the SQLite dump as a reference of known-good vendor records
  (e.g. name, UID, IBAN); a mismatch between an extracted field and the vendor's record of it
  is a signal fed into the decision, never an auto-correction of the extraction — the
  extraction score is judged against what the invoice prints, so `src/decision/` must read
  from the extraction, not write to it.
- Decision: The decision rule starts conservative: `not_pay` unless the extraction is
  complete enough to validate and every applicable check passes. In this domain, paying
  something that should have been held is worse than holding something that was fine; this is
  a v1 rule, expected to move once train data is available (task 4.1, 6.4).

## Risks / Trade-offs
- Unknown db-dump schema until data download → the validation module's queries are written
  against an assumed shape (issuer identity + IBAN lookups), documented as an assumption to
  revisit in task 4.1 once `data/*.sqlite` is inspected.
- Hosted endpoint availability/rate limits are still untested in practice (credentials exist
  in `.env`, but no call has been made yet) → the LLM client must fail loudly rather than
  silently guess, so a batch run's failures are visible and the affected invoices retriable.
- JSON-mode/structured-output support of the specific Apertus deployment behind
  `LLM_BASE_URL` is unconfirmed → fallback is a strict prompt plus validation retry, slightly
  less reliable than native structured output; revisit once the endpoint is reachable.

## Migration Plan
Net new code; nothing existing to migrate. Rollout: implement against the schema → run
`make download-data` → smoke-test on a handful of train invoices → run the full pipeline on
train → `make score` → tune the decision rule → run on test → submit.

## Open Questions
- Does the Apertus deployment behind `LLM_BASE_URL` accept images directly (multimodal), or
  does it need text extracted first (OCR) for scans and photos? The endpoint is reachable
  (credentials are in `.env`); this is now answerable by a real call during task 3.1, not
  blocked on obtaining access.
- What tables and columns does the company's SQLite dump actually expose? Confirm once
  `make download-data` is run (task 6.1, also no longer blocked on a token) and task 4.1
  inspects the result.
- What are the real fraud/error signals among train's refused invoices? To be discovered by
  data analysis once train is downloaded; expected to update the decision rule as a follow-up
  change rather than block this one.
