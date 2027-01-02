# ADR 0002: Exclude Recipient PII from Audit Logs

## Status

Accepted

## Context

Hub audit logs (`audit.jsonl`) are collected hourly and stored in a central support bucket accessible to dispatch support engineers, QA analysts, and carrier onboarding staff across all regions.

## Decision

Operational audit log entries must record only operational identifiers and workflow metadata:

- Allowed fields: `timestamp`, `event`, `depot_id`, `tracking_code`, `manifest_id`, `service_tier`, `status`, `fee_cents`.
- Prohibited fields: recipient personal information, including `recipient_name`, `recipient_address`, phone numbers, and email addresses.

## Consequences

- Support engineers can trace dispatch incidents using `tracking_code` and `manifest_id` without exposing customer names or home addresses in shared logs.
- Any investigation requiring recipient details must query the access-controlled depot database directly.
