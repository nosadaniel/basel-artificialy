# Project Context

## Purpose
Hack Apertus Basel submission for the Artificialy challenge, "To Pay, or Not to Pay":
build a system that reads vendor invoices received by a fictional company (Elsinore
Research AG) — PDFs, scans and phone photos in German, French, Italian and English — and,
for each one, (1) extracts the fields a payment needs as structured data, and (2) decides
`pay` or `not_pay`. Predictions are submitted to Kaggle and ranked by the product of
extraction accuracy and decision balanced accuracy.

## Tech Stack
- Python >=3.12, managed with `uv` (`make install`, `uv add <package>`)
- Pydantic v2 for every structured data model (`utils/models.py` is the given example)
- pandas for CSV I/O (submission files, train/test data)
- ruff for linting and formatting (`make lint`, `make format`)
- pytest for tests (`make test`)
- Apertus v1.5 (8B or 70B), the only model family allowed, reached over an
  OpenAI-compatible endpoint (e.g. the CSCS / Keera Gateway)
- LangChain (`langchain-openai`'s `ChatOpenAI`) as the Apertus client, and LangGraph for
  orchestrating the multi-step, multi-agent extraction workflow
- OpenSpec for spec-driven planning (`openspec/`)

## Project Conventions

### Code Style
- Follow `ruff` as configured in `pyproject.toml` (line length 100); `make lint` must pass
  and `make format` must leave no diff before a commit.
- Full type hints on every function signature and class attribute. Use PEP 604 unions
  (`str | None`) and builtin generics (`list[str]`, `dict[str, int]`), never
  `typing.Optional`/`List`/`Dict` — matches `utils/` throughout.
- Use `enum.StrEnum` for closed sets of string constants (see `utils/constants.py`), never
  raw string literals scattered across modules.
- Imports grouped standard library / third-party / local, each group alphabetized, one
  blank line between groups (ruff's isort rules handle this automatically).
- Docstrings only where the *why* isn't obvious from the signature and names — a short
  one-liner on a class or function, Google-style `Args:`/`Returns:`/`Raises:` only for
  non-trivial public functions (see `utils/metric.py: Scorer.run` for the house style). No
  docstring that just restates the signature.
- No commented-out code, no unlabeled `TODO`s — track follow-up work in `tasks.md` or a new
  OpenSpec change instead.

### Strict Typing
- All new code is fully annotated; no untyped `def`, no bare `Any` without a comment
  explaining why it's unavoidable.
- Treat type errors as build errors: run a strict-mode type checker (`pyright` or
  `mypy --strict`) before merging. Neither is wired into `make lint` yet — add one as the
  first implementation task of the pipeline change rather than relying on manual review.
- Validate every boundary (an LLM response, a CSV row, a db row) through a Pydantic model;
  never pass a raw `dict` across a module boundary.

### Data Modeling
- Any structured data crossing a function or module boundary (an LLM response, a
  submission row, a validation result, a decision) is a Pydantic v2 `BaseModel` — not a
  plain `dict`, `dataclass`, or `NamedTuple` — consistent with `utils/models.py`
  (`InvoiceExtraction`, `Prediction`, `GroundTruth`, `ExtractionScore`, `RunScore`).
- Use `frozen=True` for value objects representing an immutable result (a prediction, a
  score), as `Prediction`/`GroundTruth`/`ExtractionScore`/`RunScore` already do.
- Validate at the boundary with `field_validator` (normalize casing, reject malformed
  dates, etc.) rather than scattering `if` checks through business logic downstream.
- `utils/` is the given schema and scoring code: extend it only by composition from `src/`
  (new models that reference `InvoiceExtraction`, `Prediction`, etc.) — never fork or
  duplicate a type it already defines, and never edit `utils/` itself.

### Architecture Patterns
- `utils/` is frozen: imported from `src/`, never modified.
- `src/` is organized by capability, mirroring the OpenSpec capabilities under
  `openspec/specs/` (e.g. `src/llm/`, `src/extraction/`, `src/decision/`,
  `src/pipeline.py`) — a module's responsibility stays inside its own capability's folder.
- Every external boundary (the LLM endpoint, the SQLite db dump, the filesystem) sits
  behind a small interface/class so it can be swapped or faked in tests without touching
  business logic (e.g. a `DocumentReader` interface for PDFs/scans/photos).
- No hidden global state or module-level singletons for configuration. Configuration
  (`LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY`, …) is loaded once at the entry point and
  passed explicitly down the call chain.

### Testing Strategy
- `pytest`, run via `make test`; tests under `tests/` mirror `src/`'s module layout.
- Unit tests fake the LLM client and the db — `make test` must pass with no network call
  and no real SQLite file present.
- Every new module ships with at least one test before being considered done; a bug fix
  ships with a regression test that fails without the fix.
- Validating the pipeline against real competition data (train) is a distinct, explicitly
  labeled step (`make score` against `data/train.csv`), never silently folded into the
  default test suite since it needs downloaded data and a live Apertus endpoint.

### Formatting & Production Rules
- `make format` and `make lint` must both be clean before a commit — no formatting left to
  manual judgment.
- Use `logging` (see `utils/logging_setup.setup_logger`) for anything beyond CLI output the
  user explicitly asked for; no stray `print()`.
- Fail loudly: raise a typed exception, or log and skip, rather than silently defaulting on
  invalid input — especially for LLM, network, or db errors. Never a bare `except:`.
- Secrets (`LLM_API_KEY`, Kaggle tokens) come only from the environment / a local `.env`;
  never hardcoded, never logged, never committed (`.gitignore` already excludes `.env`).

### Git Workflow
- Trunk-based development: `main` is always in a submittable state.
- Every feature or spec being implemented lives on its own branch, opened as a pull
  request into `main`; no direct commits to `main` beyond trivial fixes (typos, formatting,
  docs).
- Branch naming: `<type>/<short-description>` (e.g. `feat/invoice-extraction`,
  `fix/iban-validation`), matching the commit convention below.
- Commits follow Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`,
  `test:`), consistent with the existing history (`git log --oneline`).
- Commit small: one commit per completed task in a change's `tasks.md`, not one giant
  commit per feature or per PR. Each commit is a meaningful, implemented unit of the
  plan — never a WIP or a partial/broken step — and must pass `make lint` and `make test`
  on its own, so history stays bisectable and `main` is buildable at every commit.
- A PR merges only once `make lint`, `make format` (no diff) and `make test` pass, and —
  for anything behavior-affecting — after its OpenSpec proposal under `openspec/changes/`
  has been reviewed per `openspec/AGENTS.md`.
- CI: `.github/workflows/ci.yml` runs `make lint` and `make test` on every pull request
  into `main`, as a required, automated check — it does not replace running them locally
  first. CI has no access to `LLM_API_KEY`/`KAGGLE_API_TOKEN`/any project secret (only
  GitHub's own auto-provided token, for checkout); this is by design, not a gap to fill —
  it's exactly why the Testing Strategy above requires every test to run on fakes with no
  real network call.
- Push the branch (`git push -u origin <branch>`) once its commits are ready for review;
  don't accumulate unpushed work on a long-lived local branch.
- Open the PR with the GitHub REST API directly, not `gh pr create`:
  `gh api repos/<owner>/<repo>/pulls -X POST -f title="..." -f head="<branch>" -f base="main"`,
  then (since that endpoint doesn't take a body on creation) set the description with
  `gh api repos/<owner>/<repo>/pulls/<number> -X PATCH -f body="..."`. `gh pr create`'s
  GraphQL mutation rejects fine-grained personal access tokens with
  `Resource not accessible by personal access token`, even with `Pull requests: Read and
  write` granted — a known rough edge of GitHub's GraphQL API with fine-grained PATs on some
  mutations; the REST endpoint works with the same token. The GitHub web UI is always a
  fallback.
- Prefer squash merges to keep `main`'s history linear; avoid merge commits for
  single-branch features.
- Commit authorship stays human: every commit is authored, and its message written, as the
  person who reviewed and approved it — not the assistant that helped draft the change.
  Commits carry no AI co-author trailer (no `Co-Authored-By: Claude …` or similar) and no
  other mention of AI assistance in the message; an assistant preparing a commit on
  someone's behalf must not add one.

## Domain Context
- Two questions per invoice: what does it say (structured extraction into
  `InvoiceExtraction`) and do we pay it (`pay` / `not_pay`).
- Scored on Kaggle by the product of per-field extraction accuracy and the balanced
  accuracy of the decision (`utils/metric.py`). Extraction is judged against the printed
  values, errors included — a wrong total printed on the invoice is still the "right"
  extraction; whether to pay it is the separate question.
- Must run fully on-prem/offline against Apertus because invoice data is sensitive and
  multilingual; no data leaves the on-prem environment.
- `train` (400 invoices + answers) is for internal evaluation and iteration; `test` (200
  invoices, no answers) is what gets submitted to Kaggle.

## Important Constraints
- Submissions must use the Apertus v1.5 model family only (per the HackApertus T&Cs and
  model requirements).
- The template's layout (`README.md`, `utils/`, `tests/`, `src/`, `Makefile`, etc.) must
  not be renamed or moved — judges and tooling expect the template shape.
- `data/` is never committed (git-ignored); each contributor downloads it with their own
  Kaggle token via `make download-data`.
- The pipeline must run end-to-end with no manual step, from invoice files to
  `submission.csv` — judges re-run it.
- Deliverable limits: technical report ≤6 pages (pdf, excl. references), demo video ≤2
  minutes, pitch deck ≤10 slides.

## External Dependencies
- **Apertus v1.5 (8B/70B)** — the only model family allowed for predictions, reached over
  an OpenAI-compatible endpoint configured by `LLM_NAME` / `LLM_BASE_URL` / `LLM_API_KEY`
  (e.g. CSCS / Keera Gateway).
- **Kaggle** — hosts the competition, the data (`make download-data`), and the
  submission/leaderboard; requires each contributor's own API token, either as
  `~/.kaggle/access_token` or the `KAGGLE_API_TOKEN` environment variable (kept in the
  local, git-ignored `.env`), never shared or committed.
- **uv** — Python environment and dependency manager (`make install`); add packages with
  `uv add`, not by hand-editing `pyproject.toml`.
- **OpenSpec** — spec-driven planning (`openspec/`); any new capability or architecture
  change goes through a change proposal before implementation, per `openspec/AGENTS.md`.
- **GitHub** — hosts the repo and runs CI (`.github/workflows/ci.yml`). Pushing branches
  and opening PRs locally uses `gh`, authenticated either via its own login or a personal
  access token (`GITHUB_TOKEN`, repo scope, kept in the local, git-ignored `.env` like the
  other tokens above) — never shared or committed. CI itself does not use this token; it
  runs with only GitHub's own auto-provided per-run token.
