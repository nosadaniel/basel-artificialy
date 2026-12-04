## 1. Project setup
- [ ] 1.1 Add `python-dotenv` and an OpenAI-compatible client dependency (e.g. `openai`) with
      `uv add`; add a PDF/image handling library once task 3.1's open question is resolved
- [ ] 1.2 Add `.env.example` documenting `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` and
      `KAGGLE_API_TOKEN` with no real values; `.env` itself (which already holds the real
      values) stays git-ignored (already covered by `.gitignore`)

## 2. Apertus client (`src/llm/`)
- [ ] 2.1 Load and validate `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` from the environment,
      raising a clear error before any network call if one is missing
- [ ] 2.2 Implement a thin OpenAI-compatible chat client wrapper used by extraction
- [ ] 2.3 Unit test the missing-configuration error path (no network call needed)

## 3. Invoice extraction (`src/extraction/`)
- [ ] 3.1 Confirm whether the Apertus deployment behind `LLM_BASE_URL` accepts images
      directly (multimodal) or needs OCR text first; define the `DocumentReader` interface
      that turns one invoice file (generated PDF, scanned PDF, or phone photo) into
      model-ready input content accordingly
- [ ] 3.2 Build the extraction prompt from `InvoiceExtraction.model_json_schema()`
- [ ] 3.3 Parse the model response with `InvoiceExtraction.model_validate_json`, with one
      corrective retry on `ValidationError`, returning `None` if both attempts fail
- [ ] 3.4 Unit test the parse-and-retry logic with a fake LLM client (no real endpoint needed)

## 4. Payment validation & decision (`src/decision/`)
- [ ] 4.1 Once `data/*.sqlite` is downloaded (depends on task 6.1), inspect its schema and
      record the vendor/record fields available for cross-checking (update `design.md`'s
      assumption)
- [ ] 4.2 Implement the cross-check against the company record dump (issuer identity and
      IBAN at minimum), returning a per-check passed/failed/not-evaluable result
- [ ] 4.3 Implement the conservative `pay`/`not_pay` rule on top of the cross-check results
- [ ] 4.4 Unit test the decision rule against fixed validation results (no db needed for this
      layer)

## 5. Submission pipeline (`src/pipeline.py`)
- [ ] 5.1 Wire extraction → validation → decision over a directory of invoice files,
      continuing past a single invoice's failure rather than aborting the batch
- [ ] 5.2 Write `submission.csv` with the columns and JSON shape
      `utils.metric.SubmissionReader` expects
- [ ] 5.3 Document the run command (`uv run python -m ...` or a new `Makefile` target) once
      it has been exercised against real data

## 6. Validation against real data (credentials available in `.env`, not yet run)
- [ ] 6.1 Run `make download-data` with `KAGGLE_API_TOKEN` from `.env` (export it, or use
      `~/.kaggle/access_token`, per the README)
- [ ] 6.2 Smoke-test the pipeline on a handful of train invoices
- [ ] 6.3 Run the full pipeline on train and `make score` against `data/train.csv`
- [ ] 6.4 Revisit the decision rule (task 4.3) based on what the extraction and
      classification scores show
