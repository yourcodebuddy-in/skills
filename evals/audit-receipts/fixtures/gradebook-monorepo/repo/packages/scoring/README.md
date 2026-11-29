# @markbook/scoring

Grade calculations for schools: percentages, letter grades, late penalties, weighted averages, class statistics and roster files. No dependencies, ESM only, Node 22.18 or later.

```sh
npm install @markbook/scoring
```

```ts
import { latePenaltyPercent, letterGrade, percentOf, weightedAverage } from "@markbook/scoring";

const percent = percentOf(43, 50); // 86
letterGrade(percent); // "B"
latePenaltyPercent("2026-03-10T23:59:00Z", "2026-03-12T08:00:00Z"); // 20
```

## Percentages and letters

### `percentOf(points, maxPoints)`

Points as a percentage of the maximum, unrounded. Returns 0 when `maxPoints` is 0.

### `displayPercent(percent)`

A percentage rounded to one decimal place, as a string: `displayPercent(66.666)` is `"66.7%"`.

### `letterGrade(percent, scale?)`

The letter for a percentage. The default scale is A from 90, B from 80, C from 70, D from 60 and F below that. Each band includes its lower edge, so exactly 80 is a B.

The percentage is rounded to the nearest whole number before the band is chosen, so 89.5 is an A and 89.4 is a B. Pass your own `scale` as an array of `{ letter, min }`, highest band first. Throws a `RangeError` for `NaN` or an infinite percentage.

`DEFAULT_SCALE` is the default scale.

## Late work

A `LatePolicy` is `{ perDayPercent, maxPercent, graceMinutes }`. `DEFAULT_LATE_POLICY` takes 10% off per day, up to 50%, after 15 minutes' grace.

### `daysLate(dueAt, submittedAt, graceMinutes = 0)`

Whole days late, where any part of a day counts as a day. Both times are ISO 8601 strings.

### `latePenaltyPercent(dueAt, submittedAt, policy?)`

The penalty as a percentage of the points awarded: days late times `perDayPercent`, capped at `maxPercent`.

### `applyLatePenalty(points, penaltyPercent)`

Points after the penalty, to two decimal places: `applyLatePenalty(18, 20)` is `14.4`.

## Averages

### `weightedAverage(items, categories)`

The weighted average percentage of one student's work. `items` are `{ category, points, maxPoints }`, with `points: null` for work that isn't graded yet; `categories` are `{ name, weight }`. Points are added up within a category, then the categories are weighted.

A category with no graded work yet is left out, and the other categories' weights are scaled up to fill its share. Returns `null` when nothing is graded.

### `buildGradebook(students, assignments, submissions, categories)`

A gradebook: one row per student, with a cell per assignment (the points, or `null`) and the student's weighted average, plus the class average. Students and submissions are matched by `studentNumber`.

## Statistics

`mean(values)`, `median(values)` and `classStats(values)`, which returns `{ count, mean, median, high, low }`. Each is `null` for an empty list.

## Rosters

### `parseRoster(text)`

Reads a roster CSV with the columns `email`, `name` and `student_number`, and optionally `guardian_email`. Headers are matched without regard to case or spacing, so `Student Number` works. Quoted fields may contain commas, line breaks and doubled quotes (`""`), and files may use either LF or CRLF line endings. Blank lines are skipped.

Throws a `RosterError` with the `row` (the header is row 1) and `column` of the first problem.

`parseCsv(text)` is the CSV reader on its own; it returns an array of rows of fields.

## Grade emails: `@markbook/scoring/report`

```ts
import { formatGradeLine } from "@markbook/scoring/report";
```

`formatGradeLine(item)` turns a `FeedItem` (a released grade from the Markbook portal's feed) into one line of a grade email, such as `Maya Chen, Biology: Cell quiz 92% (A)`. `describeScore(score)` gives the `92% (A)` part.

## Types

`LatePolicy`, `Category`, `ScoredItem`, `ClassStats`, `RosterRow`, `FeedItem`, `Band` and the `Gradebook*` types are exported from the main entry.

## Versioning

We follow semver. A change to what a documented function returns for the same input is a major version.
