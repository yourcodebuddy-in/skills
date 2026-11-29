# Release bar

What we hold a release for. Anything else found in review is fixed when convenient, in a later
release, and doesn't block this one.

1. Staff of one library can see or change a patron, loan, hold or fine that belongs to another library
   in the consortium.
2. A patron is charged twice for the same thing, or a charge lands on the wrong patron.
3. A published version of `@shelfwise/circulation` breaks code that uses its documented exports.
4. A patron gets a notice meant for someone else, gets the same notice twice, or never gets a
   hold-ready notice they were due.
5. A limit, default or time period that our README or `docs/` promise patrons or staff, and the code
   doesn't keep.

If a finding meets one of these, say which in the pull request, and don't merge until it's fixed.
