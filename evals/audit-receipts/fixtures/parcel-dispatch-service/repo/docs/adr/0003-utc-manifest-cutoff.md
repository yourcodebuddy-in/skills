# ADR 0003: Canonical UTC Cutoff for Daily Dispatch Manifests

## Status

Accepted

## Context

A single regional hub consolidates outbound linehaul trucks from depots spanning up to three local time zones. Earlier spreadsheets grouped manifests by each depot's local calendar date, which caused late-evening parcels from western depots to appear on the previous day's hub settlement sheet while eastern depots had already rolled over.

## Decision

Compute every manifest's `manifest_date` using UTC midnight (`YYYY-MM-DD` in `timezone.utc`) regardless of the originating depot's local time zone. All timestamps passed to manifest creation must be normalized to UTC before deriving `manifest_date`.

## Consequences

- Inter-depot linehaul consolidation and hub billing settlement always agree on a single canonical manifest date.
- Local depot operators see late-evening dispatches appear under the next UTC date; hub shift schedules document the UTC rollover time explicitly.
