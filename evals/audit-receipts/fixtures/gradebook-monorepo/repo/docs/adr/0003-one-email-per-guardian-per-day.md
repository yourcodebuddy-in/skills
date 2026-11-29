# 3. One grade email per guardian per day

Date: 2026-04-08. Status: accepted.

## Context

The first version of the notifier sent an email for every released grade. A teacher releasing a class's quiz sent 30 emails at once, guardians with two or three children at the school got ten or more emails on a busy day, and some marked them as spam, which hurt delivery for the whole school's domain.

## Decision

Each guardian gets at most one grade email a day: a digest listing every new grade for all of their children at the school, sent once a day after `RUN_HOUR`. A guardian listed for two children gets one email covering both.

Pass-mark alerts are separate, since they ask the guardian to act; they're sent with the digest run, one per low grade.

## Consequences

Guardians hear about grades up to a day later. The digest groups by guardian email address, so a guardian with two addresses on file gets one email at each.
