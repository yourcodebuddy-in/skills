# 3. Keep receipts for seven years, even for deleted claims

Date: 2026-02-17
Status: accepted

## Context

Employees delete draft and rejected claims, often after attaching the receipts. Tax authorities in
several of our customers' countries can ask to see any receipt an employee was reimbursed for, or tried
to be, for up to seven years. Two customers have asked us for receipts of claims that were deleted.

## Decision

- Deleting a claim marks it deleted (`status = 'deleted'`, `deleted_at`). It doesn't remove the claim's
  rows or its receipt files.
- Receipt files are named by the SHA-256 of their content, so a file is stored once however many claims
  it's attached to.
- A yearly job, not yet built, will remove receipt files older than seven years that no remaining claim
  needs.

## Consequences

The receipts folder only grows until the yearly job exists. At our expected volume (about 100,000
receipts a year, 300 KB each) that is about 30 GB a year, which is acceptable.
