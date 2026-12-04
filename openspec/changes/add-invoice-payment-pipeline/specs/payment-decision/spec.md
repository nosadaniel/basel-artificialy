## ADDED Requirements

### Requirement: Cross-Check Against Company Records
The system SHALL validate an invoice's extracted fields (at least the issuer's identity and
the payment's IBAN) against the company's record dump and SHALL record, for each invoice,
which checks passed, which failed, and which could not be evaluated because a needed field
was missing.

#### Scenario: Known vendor, matching payment details
- **WHEN** the extracted issuer and IBAN match an existing record in the company dump
- **THEN** the validation result for that invoice marks those checks as passed

#### Scenario: Mismatch against a known vendor's record
- **WHEN** the extracted IBAN or issuer identity differs from the company dump's record for
  that vendor
- **THEN** the validation result marks the mismatching check as failed, without altering the
  extracted values

#### Scenario: Field missing from the extraction
- **WHEN** a field a check depends on was not extracted (is `None`)
- **THEN** that check is marked as not evaluable, rather than passed or failed

### Requirement: Pay / Not-Pay Decision
The system SHALL decide `pay` or `not_pay` for each invoice from its extraction and its
validation result, defaulting to `not_pay` whenever a check needed for confidence could not
be evaluated or failed.

#### Scenario: All checks pass
- **WHEN** every validation check that applies to an invoice passes
- **THEN** the decision is `pay`

#### Scenario: A check fails
- **WHEN** at least one validation check fails
- **THEN** the decision is `not_pay`

#### Scenario: Extraction incomplete
- **WHEN** the extraction itself is `None` or missing a field a decision check needs
- **THEN** the decision is `not_pay`
