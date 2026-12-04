## 1. Project setup
- [x] 1.1 Add dependencies with `uv add`: `langchain-core`, `langchain-openai` (the Apertus
      client), `langgraph` (extraction orchestration), `python-dotenv`, `pdfplumber`
      (native PDF text), `pypdfium2` (PDF page → image rendering), and `python-doctr` (OCR
      for scans/photos)
- [x] 1.2 Add `.env.example` documenting `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` and
      `KAGGLE_API_TOKEN` with no real values; `.env` itself (which already holds the real
      values) stays git-ignored (already covered by `.gitignore`)
- [x] 1.3 Wire a strict-mode type checker (`pyright` or `mypy --strict`) into the project
      (config + a `Makefile`/`make lint` hook) so `src/` is checked before merging, per
      `project.md`'s Strict Typing convention

## 2. Apertus client (`src/llm/`, via LangChain)
- [x] 2.1 Load and validate `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` from the environment,
      raising a clear error before any network call if one is missing
- [x] 2.2 Construct a LangChain `ChatOpenAI` client (`langchain_openai.ChatOpenAI`)
      configured with `base_url=LLM_BASE_URL`, `api_key=LLM_API_KEY`, `model=LLM_NAME`; this
      one client instance is used by every node (raw-read, structuring) in the extraction
      graph, for both text-only and multimodal (image) calls
- [x] 2.3 Unit test the missing-configuration error path (no network call needed)

## 3. Document-to-image conversion node (`src/extraction/images.py`)
- [x] 3.1 Render every page of a PDF (generated or scanned) to an image with `pypdfium2`;
      pass a phone photo through unchanged (a plain function, wired into the graph as its
      entry node in task 7.4)
- [x] 3.2 Unit test the conversion against a small fixture PDF and a fixture image (no
      network, no real invoice data needed)

## 4. Shared structuring agent node (`src/extraction/structuring.py`)
- [x] 4.1 Define the structuring agent as a LangGraph node using the Apertus client's
      `.with_structured_output(InvoiceExtraction)`, given arbitrary input text (a Track A
      raw read, or Track B's OCR'd/native text), rather than hand-building a JSON Schema
      prompt and parsing it manually
- [x] 4.2 Express the one-retry-on-failure requirement as a conditional edge back to the
      structuring node, bounded to exactly one retry; the node returns `None` for that call
      if the retry also fails to produce a valid `InvoiceExtraction`
- [x] 4.3 Unit test the node and its retry edge with a fake/mocked `ChatOpenAI` (no real
      endpoint needed)

## 5. Track A: agentic multimodal extraction nodes (`src/extraction/track_a.py`)
- [ ] 5.1 Implement the raw-read node: given an invoice's page image(s) (from task 3), call
      the shared Apertus client (multimodal) for a free-text summary of what it sees and
      which fields matter and where
- [ ] 5.2 Add the graph edge from the raw-read node to the shared structuring node (task 4)
      to produce Track A's `InvoiceExtraction`
- [ ] 5.3 Unit test the two-node subgraph with fake LLM responses for both stages

## 6. Track B: OCR-based extraction node (`src/extraction/track_b.py`)
- [ ] 6.1 Read a generated PDF's embedded text natively with `pdfplumber` (no OCR)
- [ ] 6.2 Run `docTR` on the page image of a scanned PDF or phone photo to obtain text
- [ ] 6.3 Wrap native-text/OCR acquisition as one graph node, with an edge into the shared
      structuring node (task 4) to produce Track B's `InvoiceExtraction`
- [ ] 6.4 Unit test native-text and OCR paths separately with fixtures (fake OCR output is
      fine; no real endpoint needed for the structuring step, reuse task 4's fakes)

## 7. Extraction graph: arbitration and assembly (`src/extraction/arbitration.py`,
   `src/extraction/graph.py`)
- [x] 7.1 Define the fixed, business-required field set used for completeness scoring
      (cross-reference the fields `src/decision/` validates in task 8.2)
- [x] 7.2 Implement the arbitration node: score Track A's and Track B's extractions by
      required-field completeness and select the whole winner, with a documented tiebreak
      (default: Track A) and the both-`None` case passing `None` through
- [x] 7.3 Unit test scoring and selection, including the tie and both-failed cases, with
      fixed `InvoiceExtraction` fixtures (no LLM or OCR needed)
- [ ] 7.4 Assemble the full extraction graph: a state schema (the document, its page
      image(s), Track A's raw read, Track B's acquired text, each track's
      `InvoiceExtraction`, the arbitration winner) wiring image conversion (task 3) → Track
      A (task 5) and Track B (task 6), in parallel, → arbitration (task 7.2) into one graph,
      exposed as a single callable the pipeline (task 9) invokes
- [ ] 7.5 Integration-test the assembled graph end-to-end with fakes for every LLM/OCR call,
      asserting the final state's winning extraction matches what task 9's pipeline expects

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
- [ ] 9.1 For each invoice file in a directory, invoke the extraction graph (task 7.4) to
      get the winning extraction, then run validation and decision on it, continuing past a
      single invoice's failure rather than aborting the batch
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
