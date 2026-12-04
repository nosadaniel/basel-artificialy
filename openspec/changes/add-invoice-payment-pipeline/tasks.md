## 1. Project setup
- [ ] 1.1 Add dependencies with `uv add`: an OpenAI-compatible client (e.g. `openai`),
      `python-dotenv`, `pdfplumber` (native PDF text), `pypdfium2` (PDF page → image
      rendering), and `python-doctr` (OCR for scans/photos)
- [ ] 1.2 Add `.env.example` documenting `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` and
      `KAGGLE_API_TOKEN` with no real values; `.env` itself (which already holds the real
      values) stays git-ignored (already covered by `.gitignore`)

## 2. Apertus client (`src/llm/`)
- [ ] 2.1 Load and validate `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` from the environment,
      raising a clear error before any network call if one is missing
- [ ] 2.2 Implement a thin OpenAI-compatible chat client wrapper, supporting both a
      text-only call (for the structuring agent) and a multimodal call (image + text, for
      Track A's raw-read agent)
- [ ] 2.3 Unit test the missing-configuration error path (no network call needed)

## 3. Document-to-image conversion (`src/extraction/images.py`)
- [ ] 3.1 Render every page of a PDF (generated or scanned) to an image with `pypdfium2`;
      pass a phone photo through unchanged
- [ ] 3.2 Unit test the conversion against a small fixture PDF and a fixture image (no
      network, no real invoice data needed)

## 4. Shared structuring agent (`src/extraction/structuring.py`)
- [ ] 4.1 Build the structuring prompt from `InvoiceExtraction.model_json_schema()`, given
      arbitrary input text (a Track A raw read, or Track B's OCR'd/native text)
- [ ] 4.2 Parse the model response with `InvoiceExtraction.model_validate_json`, with one
      corrective retry on `ValidationError`, returning `None` if both attempts fail
- [ ] 4.3 Unit test the parse-and-retry logic with a fake LLM client (no real endpoint
      needed)

## 5. Track A: agentic multimodal extraction (`src/extraction/track_a.py`)
- [ ] 5.1 Implement the raw-read agent: given an invoice's page image(s), prompt Apertus
      (multimodal) for a free-text summary of what it sees and which fields matter and
      where
- [ ] 5.2 Wire the raw read into the shared structuring agent (task 4) to produce Track A's
      `InvoiceExtraction`
- [ ] 5.3 Unit test the two-stage wiring with fake LLM responses for both stages

## 6. Track B: OCR-based extraction (`src/extraction/track_b.py`)
- [ ] 6.1 Read a generated PDF's embedded text natively with `pdfplumber` (no OCR)
- [ ] 6.2 Run `docTR` on the page image of a scanned PDF or phone photo to obtain text
- [ ] 6.3 Wire the resulting text into the shared structuring agent (task 4) to produce
      Track B's `InvoiceExtraction`
- [ ] 6.4 Unit test native-text and OCR paths separately with fixtures (fake OCR output is
      fine; no real endpoint needed for the structuring step, reuse task 4's fakes)

## 7. Extraction arbitration (`src/extraction/arbitration.py`)
- [ ] 7.1 Define the fixed, business-required field set used for completeness scoring
      (cross-reference the fields `src/decision/` validates in task 8.2)
- [ ] 7.2 Score Track A's and Track B's extractions by required-field completeness and
      select the whole winner, with a documented tiebreak (default: Track A) and the
      both-`None` case passing `None` through
- [ ] 7.3 Unit test scoring and selection, including the tie and both-failed cases, with
      fixed `InvoiceExtraction` fixtures (no LLM or OCR needed)

## 8. Payment validation & decision (`src/decision/`)
- [ ] 8.1 Once `data/*.sqlite` is downloaded (depends on task 10.1), inspect its schema and
      record the vendor/record fields available for cross-checking (update `design.md`'s
      assumption)
- [ ] 8.2 Implement the cross-check against the company record dump (issuer identity and
      IBAN at minimum), returning a per-check passed/failed/not-evaluable result
- [ ] 8.3 Implement the conservative `pay`/`not_pay` rule on top of the cross-check results
- [ ] 8.4 Unit test the decision rule against fixed validation results (no db needed for
      this layer)

## 9. Submission pipeline (`src/pipeline.py`)
- [ ] 9.1 Wire Track A → Track B → arbitration → validation → decision over a directory of
      invoice files, continuing past a single invoice's failure rather than aborting the
      batch
- [ ] 9.2 Write `submission.csv` with the columns and JSON shape
      `utils.metric.SubmissionReader` expects
- [ ] 9.3 Document the run command (`uv run python -m ...` or a new `Makefile` target) once
      it has been exercised against real data

## 10. Validation against real data (credentials available in `.env`, not yet run)
- [ ] 10.1 Run `make download-data` with `KAGGLE_API_TOKEN` from `.env` (export it, or use
       `~/.kaggle/access_token`, per the README)
- [ ] 10.2 Smoke-test the pipeline on a handful of train invoices, across all 3 capture
       qualities
- [ ] 10.3 Run the full pipeline on train and `make score` against `data/train.csv`
- [ ] 10.4 Compare Track A vs Track B's actual win rate and extraction accuracy by capture
       quality; reconsider the tiebreak default and whether PaddleOCR is worth adding
       alongside docTR (task 6.2)
- [ ] 10.5 Revisit the decision rule (task 8.3) based on what the extraction and
       classification scores show
