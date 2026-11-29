# Release bar

What we hold a release for. When you review a change or a release, check it against these points. If something meets one of them, it blocks the release until it's fixed. Anything that doesn't is fix-when-convenient: raise it, file it, and keep shipping.

1. **Student privacy.** Someone can see the grades, submitted work or contact details of a student they have no right to see: another student, a guardian of someone else's child, or a teacher who doesn't teach them.
2. **Wrong grades.** A recorded grade, or the grade or letter on a student's own grade page, differs from what the assignment's points and our grading rules give.
3. **Wrong guardian emails.** A guardian is emailed about a student who isn't theirs, or is told their child is below the pass mark when they aren't.
4. **Breaking the package.** A release of `@markbook/scoring` changes what a documented function returns without a new major version.
5. **Docs that mislead.** Our READMEs or API docs promise a behaviour, default or limit that the code doesn't have, in a way someone would act on.

Slowness, tidiness, missing tests and awkward error messages don't block a release on their own. They do block it if they cause one of the five.
