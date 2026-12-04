## ADDED Requirements

### Requirement: Batch Run Over a Directory of Invoices
The system SHALL run extraction and decision over every invoice file in a given directory and
SHALL continue past a single invoice's failure rather than aborting the batch.

#### Scenario: One invoice fails, the rest succeed
- **WHEN** extraction or decision raises for one invoice file in the batch
- **THEN** the run logs the failure for that invoice, records it with a `None` extraction
  and/or disposition, and continues processing the remaining invoices

### Requirement: Submission File Format
The system SHALL write the batch's results as a CSV file with exactly the columns
`utils.constants.SubmissionColumn` names (`id`, `extraction`, `disposition`), one row per
invoice, with `extraction` serialized as the JSON `InvoiceExtraction.model_dump_json`
produces.

#### Scenario: Submission is scorable as-is
- **WHEN** the pipeline finishes a run over a directory
- **THEN** the written CSV can be read by `utils.metric.SubmissionReader.read_predictions`
  without modification and scored via `make score`

#### Scenario: Reproducible run
- **WHEN** the pipeline is run twice over the same directory with the same configuration
- **THEN** it produces the same `submission.csv` (same ids, same extractions, same
  dispositions), with no manual step in between
