# Portal API

JSON over HTTP. Send `Authorization: Bearer <token>` with every request except signing in. Errors are `{ "error": "<message>" }` with a 4xx or 5xx status. Anything the caller may not see answers 404.

## Sessions

`POST /api/sessions` with `{ email, password }` returns `201 { token, user }`. Sessions last 12 hours.

`DELETE /api/sessions` ends the current session.

## Classes

`GET /api/classes`: the classes a teacher teaches, or a student takes.

`POST /api/classes` (school admins): `{ name, teacherId }`, where the teacher is at the admin's school.

`GET /api/classes/:classId/roster` (the class's teacher): one page of 50 students.

| Query | Meaning |
| --- | --- |
| `sort` | `name` (default), `number` or `email` |
| `order` | `asc` (default) or `desc` |
| `page` | from 1 (default) |

Returns `{ students, total, page, pageSize }`.

`POST /api/classes/:classId/roster` (the class's teacher): a CSV body with `email`, `name`, `student_number` and optionally `guardian_email` columns. New students get accounts; everyone in the file is enrolled; guardians are added. All or nothing: if any row can't be imported, nothing is. Returns `{ enrolled, newAccounts }`, or 400 when the file can't be read and 409 when an email belongs to someone who can't be enrolled (a teacher, or a student at another school).

`GET /api/classes/:classId/stats` (the class's teacher): for each assignment, `{ id, title, count, mean, median, high, low }` over released grades, as percentages.

`GET /api/classes/:classId/at-risk` (the class's teacher): the students in the bottom tenth of the class by weighted average, lowest first.

`GET /api/classes/:classId/grades/me` (an enrolled student): `{ classId, average, letter }`, the student's weighted average over released grades and its letter.

## Assignments

`GET /api/classes/:classId/assignments`: the class's assignments, by due date.

`POST /api/classes/:classId/assignments` (the class's teacher): `{ title, category, maxPoints, dueAt, maxAttempts? }`. `category` is one of the school's grading categories; `maxAttempts` defaults to 1.

`GET /api/assignments/:assignmentId/late-preview` (an enrolled student): `{ daysLate, penaltyPercent }`, an estimate of the late penalty for handing in now, for the submit screen.

## Submissions

`POST /api/assignments/:assignmentId/submissions` (an enrolled student): `{ text, attachment? }`, where `attachment` is `{ name, contentBase64 }` of at most 1 MB. Returns `201 { id, attempt }`. A student can hand in up to the assignment's `maxAttempts` times; after that the API answers 409.

`GET /api/submissions/:submissionId`: the submission with its grade. Students can read their own submissions, and see the points and feedback once the grade is released. Teachers can read submissions in the classes they teach. `attachmentName` is the attached file's name, or `null`.

`GET /api/submissions/:submissionId/attachment`: the attached file, for the same people who can read the submission.

`PUT /api/submissions/:submissionId/grade` (the class's teacher): `{ points, feedback?, release? }`. `points` is out of the assignment's `maxPoints`. The school's late policy is applied to work handed in after the due time, by how late it was handed in: the stored points are after the penalty, and the response says what was taken off. Without `release: true` the grade is saved as a draft that students and guardians don't see.

## Internal routes

These need the `FEED_TOKEN` as the bearer token. The notifier uses them.

`GET /internal/feed?cursor=&limit=`: released grades after the cursor, oldest first, as `FeedItem`s:

| Field | Meaning |
| --- | --- |
| `submissionId`, `studentId` | ids |
| `studentName`, `className`, `assignmentTitle` | for the email |
| `guardianEmails` | everyone to tell |
| `score` | the points awarded, after any late penalty |
| `maxPoints` | the assignment's maximum points |
| `gradedAt` | when the grade was released (ISO 8601) |

Returns `{ items, cursor, more }`. Pass `cursor` back to get the next page; `more` is true while there may be more. `limit` defaults to 100, at most 500. A grade that is changed after release appears again.

`GET /internal/export?school=<id>`: `{ school, categories, students, assignments, submissions }` for one school, where `submissions` holds each student's latest released points per assignment.
