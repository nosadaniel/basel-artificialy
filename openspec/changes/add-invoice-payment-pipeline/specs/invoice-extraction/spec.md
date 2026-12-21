## ADDED Requirements

### Requirement: Document-to-Image Conversion
The system SHALL convert every invoice document into one or more page images before
extraction: each page of a PDF (generated or scanned) SHALL be rendered to an image, and a
phone photo SHALL be used as-is. Both extraction tracks start from this common image form.

#### Scenario: PDF, generated or scanned
- **WHEN** the invoice file is a PDF
- **THEN** each of its pages is rendered to an image before extraction runs

#### Scenario: Phone photo
- **WHEN** the invoice file is already an image (a phone photo)
- **THEN** it is used as-is, with no conversion step

### Requirement: Agentic Two-Stage Extraction (Track A)
The system SHALL extract fields via a two-stage LLM agentic workflow: a first agent reads the
invoice's page image(s) (multimodal) and produces a raw read — a summary of what it sees and
which fields matter and where — and a second agent turns that raw read into the fields of
`InvoiceExtraction` via the shared structuring agent.

#### Scenario: Raw read feeds the structuring agent
- **WHEN** the first agent produces its raw read and field summary for an invoice
- **THEN** that text output, not the original image, is what the structuring agent receives

#### Scenario: Track A output
- **WHEN** both stages of Track A complete for an invoice
- **THEN** Track A yields an `InvoiceExtraction`, or `None` if the structuring agent could not
  parse a valid one (per the Shared Structuring Agent Contract requirement)

### Requirement: OCR-Based Extraction (Track B)
The system SHALL extract fields via an independent OCR-based workflow: a generated PDF's
embedded text is read natively (no OCR needed), a scanned PDF's or phone photo's page image is
read with OCR, and the resulting text is passed to the shared structuring agent to produce an
`InvoiceExtraction`.

#### Scenario: Generated PDF uses native text
- **WHEN** the invoice is a generated PDF with an embedded text layer
- **THEN** Track B reads that text layer directly rather than running OCR on the rendered image

#### Scenario: Scanned PDF or phone photo uses OCR
- **WHEN** the invoice is a scanned PDF or a phone photo
- **THEN** Track B runs OCR on its page image to obtain text

#### Scenario: Shared structuring agent
- **WHEN** Track B has obtained text for an invoice, by either path
- **THEN** that text is passed to the same structuring agent Track A uses, not a separate
  parser

### Requirement: Shared Structuring Agent Contract
The system SHALL provide one structuring agent used by both tracks: given a text input (a
Track A raw read, or Track B's OCR'd or natively-read text), it SHALL return the fields of
`InvoiceExtraction`, leaving a field `None` when the input does not show it.

#### Scenario: Model response is not valid JSON for the schema
- **WHEN** the structuring agent's response cannot be parsed into `InvoiceExtraction` on the
  first attempt
- **THEN** it retries at least once with a corrective prompt before giving up

#### Scenario: Every parse attempt fails
- **WHEN** the corrective retry also fails to parse into `InvoiceExtraction`
- **THEN** the agent returns `None` for that call, so the calling track's result for that
  invoice is `None` rather than raising

### Requirement: Apertus Access Configuration
The system SHALL read the Apertus endpoint configuration exclusively from the environment
variables `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY`, and SHALL fail with a clear error
before making any request if one of them is missing. This configuration backs every agent
call: Track A's multimodal raw-read agent, and the shared structuring agent used by both
tracks.

#### Scenario: Configuration present
- **WHEN** `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` are all set
- **THEN** every agent call uses them to reach the Apertus model and no value is hardcoded in
  source

#### Scenario: Configuration missing
- **WHEN** one of `LLM_NAME`, `LLM_BASE_URL` or `LLM_API_KEY` is not set
- **THEN** the module raises a clear, actionable error before issuing any network request
