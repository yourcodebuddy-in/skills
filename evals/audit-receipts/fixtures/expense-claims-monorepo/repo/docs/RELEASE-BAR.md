# Release bar

What we hold a release for. If a change does any of these, it doesn't ship until it's fixed, however
late it is. Everything else is "fix when convenient": file it and move on.

1. Someone at one company can read or change another company's claims, receipts or employee details.
2. A reimbursement is paid twice, to the wrong person, or for an amount other than the approved total.
3. A claim can be paid with fewer approvals than the company's policy or our docs say it needs.
4. A release of `@outlay/policy` breaks code written against its documented API without a major version.
5. Bank details or API tokens end up somewhere people who shouldn't see them can read them.

When you're not sure whether something meets a point, ask in #outlay-dev before the release, not after.
