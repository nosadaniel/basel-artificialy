## ADDED Requirements

### Requirement: Required-Field Completeness Scoring
The system SHALL score each track's `InvoiceExtraction` for an invoice by how many of a
fixed, documented set of business-required fields (the fields payment validation and decision
depend on) are present and non-null.

#### Scenario: Both tracks return an extraction
- **WHEN** Track A and Track B both return a non-`None` `InvoiceExtraction` for an invoice
- **THEN** each is scored by its count of present required fields

#### Scenario: One track fails
- **WHEN** one track returns `None` for an invoice and the other does not
- **THEN** the non-`None` track wins automatically, without a score comparison

### Requirement: Whole-Extraction Winner Selection
The system SHALL select, for each invoice, the entire `InvoiceExtraction` of whichever track
scored highest on required-field completeness, and SHALL use that extraction as-is for
validation, decision and the submission — never a field-by-field merge of the two tracks.

#### Scenario: One track outscores the other
- **WHEN** Track A's score is higher than Track B's, or vice versa
- **THEN** the higher-scoring track's extraction is the one validated, decided on, and
  submitted for that invoice

#### Scenario: Tie
- **WHEN** both tracks score equally on required-field completeness
- **THEN** a fixed, documented tiebreak rule decides, rather than an arbitrary or random
  choice

#### Scenario: Both tracks fail
- **WHEN** both Track A and Track B return `None` for an invoice
- **THEN** the invoice's extraction is `None`, carried through to validation and decision the
  same way a single failed extraction already is
