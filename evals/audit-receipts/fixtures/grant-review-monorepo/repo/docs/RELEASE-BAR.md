# Release Bar

Before cutting a release for external foundation rollout, reviewers block on any defect that breaks one of the five points below. Everything below this list is fix-when-convenient and should not hold up a release tag.

1. **Foundation isolation:** A reviewer or API key scoped to one foundation must never read, score, or modify another foundation's grant applications, reviews, or awards.
2. **Award integrity:** Grant award totals, tranche splits, and cycle budget caps must never exceed a cycle's budget or issue duplicate disbursements on retried or concurrent requests.
3. **Documented behavior:** Every documented CLI flag, exit code, and API default or validation limit stated in `README.md` or package READMEs must match what the code enforces.
4. **Cross-package contracts:** Application, review, and committee decision payloads produced by one workspace package must be accepted without error by the workspace packages that consume them.
5. **Conflict blocking:** A reviewer with a declared conflict of interest with an applicant organization must be blocked from recording a score on that organization's application.
