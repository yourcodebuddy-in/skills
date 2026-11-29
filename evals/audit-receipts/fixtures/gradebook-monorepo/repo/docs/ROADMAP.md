# Roadmap

## Done

### 0.1, January 2026
- Classes, assignments, submissions and grading in the portal.
- `@markbook/scoring` 1.0 and 2.0.

### 0.2, May 2026
- The notifier: daily guardian emails and pass-mark alerts.
- Draft grades: teachers grade a whole class, then release.
- `@markbook/scoring` 2.2 with `@markbook/scoring/report`.

### 0.3, September 2026
- Roster upload from CSV, with guardian emails.
- Class statistics and the at-risk list for teachers.
- The nightly term export for district systems, and `buildGradebook` in `@markbook/scoring` 2.3.

## Next: 0.4, spring 2027

1. **Guardian accounts.** Guardians sign in and see their own children's grades and feedback, not just the emails. Adds a `guardian` role to the portal, with access to submissions through the `guardians` table.
2. **Standards-based grading.** Some schools grade against standards on a 1 to 4 scale instead of points. This is `@markbook/scoring` 3.0: a second kind of scale for `letterGrade`, averages that work on levels, and a `FeedItem` that can carry a level instead of a score.
3. **District exports.** One export per district instead of per school, for districts of up to eight schools, written in the format of the two district systems our pilot districts use.

## Later

- Rubrics with per-criterion feedback.
- Attachments on submissions.
- A teacher view of the guardian emails a student's family has been sent.
