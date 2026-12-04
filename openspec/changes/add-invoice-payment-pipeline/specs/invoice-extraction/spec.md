## ADDED Requirements

### Requirement: Structured Field Extraction
The system SHALL extract the fields of `InvoiceExtraction` from a single invoice document (a
generated PDF, a scanned PDF, or a phone photo) by prompting an Apertus model and parsing its
response into that schema, leaving a field `None` when the invoice does not print it.

#### Scenario: Extraction from a clean digital PDF
- **WHEN** a generated PDF invoice in German, French, Italian or English is given to the
  extraction module
- **THEN** it returns an `InvoiceExtraction` whose fields match what the invoice prints

#### Scenario: Extraction from a scan or phone photo
- **WHEN** the invoice is a scanned PDF or a phone photo rather than a generated PDF
- **THEN** the extraction module still returns an `InvoiceExtraction` without raising

#### Scenario: Model response is not valid JSON for the schema
- **WHEN** the model's response cannot be parsed into `InvoiceExtraction` on the first attempt
- **THEN** the extraction module retries at least once with a corrective prompt before
  giving up

#### Scenario: Every parse attempt fails
- **WHEN** the corrective retry also fails to parse into `InvoiceExtraction`
- **THEN** the module returns `None` for that invoice's extraction instead of raising, so a
  batch run can continue over the rest of the invoices

### Requirement: Apertus Access Configuration
The system SHALL read the Apertus endpoint configuration exclusively from the environment
variables `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY`, and SHALL fail with a clear error
before making any request if one of them is missing.

#### Scenario: Configuration present
- **WHEN** `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` are all set
- **THEN** the extraction module uses them to reach the Apertus model and no value is
  hardcoded in source

#### Scenario: Configuration missing
- **WHEN** one of `LLM_NAME`, `LLM_BASE_URL` or `LLM_API_KEY` is not set
- **THEN** the module raises a clear, actionable error before issuing any network request
