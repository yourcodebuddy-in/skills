# 2. Categories with no graded work are left out of averages

Date: 2026-01-26. Status: accepted.

## Context

Schools weight grading categories, for example Homework 30, Quizzes 30, Exams 40. In 1.x of `@markbook/scoring`, a category with nothing graded counted as 0%. In the first weeks of term, before any exam, every student's average was 60% at best, and students and guardians read it as failing. Teachers asked us to hide averages until every category had a grade, which leaves students without feedback for half a term.

## Decision

`weightedAverage` leaves out any category with no graded work yet and scales the remaining weights up to fill. With only homework and quizzes graded, each counts for half. Ungraded work (points `null`) is left out within a category too. The average is `null` when nothing is graded.

This is a breaking change, released as `@markbook/scoring` 2.0.0.

## Consequences

Averages early in term rest on fewer categories and can move a lot when the first exam is graded. The student's grade page shows the average as it stands, and teachers explain the weighting at the start of term.
