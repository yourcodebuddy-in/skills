# 4. The notifier reads the portal over HTTP

Date: 2026-04-08. Status: accepted.

## Context

The notifier needs released grades and, for the export, every student's points. It could open the portal's SQLite file, but then the portal's schema becomes the notifier's contract, and the two can't run on different machines.

## Decision

The notifier reads only the portal's `/internal/feed` and `/internal/export` routes, with a shared `FEED_TOKEN`. The shape of a feed item is the `FeedItem` type in `@markbook/scoring`, so both sides compile against one definition.

## Consequences

The portal can change its schema freely as long as the internal routes keep their shape. The notifier keeps its own small state database for its cursor and the emails it has sent.
