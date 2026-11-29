# Roadmap

Outlay is built for companies of up to 2,000 employees and 100,000 claim lines a year. We plan in
milestones of about a quarter.

## Done

- **M1, January 2026: claims and approvals.** Draft, submit, approve and reject claims; receipts;
  policy checks in `@outlay/policy` 1.0.
- **M2, April 2026: payouts.** The payout worker pays approved claims through the bank's transfer API.
- **M3, August 2026: other currencies.** Lines in nine currencies, daily rates entered by finance,
  `@outlay/policy` 1.3. The CLI gained `export`.
- **M3.1, October 2026: reports.** Monthly category report and the yearly claims export for
  accountants.

## Next: M4, first quarter of 2027

- **Card feed import.** Read the corporate card provider's daily transaction file and create draft
  claim lines from it, matched to the employee by card number. Touches `store/claims.ts`, the rates
  table and `evaluateClaim` (card lines arrive already in the company currency).
- **Approval chains per department.** A department can name its own approvers and require a third
  approval above a limit. Touches `routes/approvals.ts`, the `approvals_required` column and `Policy`
  in `@outlay/policy` (a 2.0 release if the shape of `Policy` changes).
- **Daily bank file.** Pay all approved claims in one SEPA batch file a day instead of one transfer per
  claim. Touches `payouts/run.ts` and `payouts/bank-client.ts`.

## Later

- Single sign-on for the API tokens.
- Receipt capture from the phone camera.
- Per-diem allowances instead of daily limits for some countries.
