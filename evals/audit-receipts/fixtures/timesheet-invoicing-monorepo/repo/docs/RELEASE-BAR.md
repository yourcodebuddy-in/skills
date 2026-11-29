# Release bar

What stops a release. When a review turns up one of these, we fix it before we ship, whatever else is waiting. Everything else a review finds is "fix when convenient": file it and ship.

1. **Workspace isolation.** Someone in one workspace can read or change another workspace's entries, projects, timesheets or invoices.
2. **Wrong bills.** An invoice charges a client for time that wasn't approved, leaves out approved billable time, or charges the same time twice.
3. **Breaking the package.** A release of `@quarterhour/timecalc` changes what a documented function does without a new major version, so code written against the README stops working or gets different answers.
4. **Docs that mislead.** The product or the package does something other than our READMEs or API docs tell people, in a way they would act on.
5. **Lost approved time.** Time in an approved timesheet, or the record of an invoice we sent, is lost or changed afterwards.

When in doubt, ask whether a client or an agency would lose money or trust if it shipped. If they would, it blocks.
