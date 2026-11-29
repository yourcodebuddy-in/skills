# Roadmap

## Done

- **0.7, May 2026.** Weekly timesheets, submission and approval. Entries lock on submit.
- **0.8, July 2026.** The export API and the first invoicer: monthly invoices per client through the accounting API, emailed to the client. `@quarterhour/timecalc` 1.3 with `billableLines`.
- **0.9, September 2026.** Hours report for managers. Webhook on submit and approve. `@quarterhour/timecalc` 1.4 with CSV helpers and `duration` text in entries.

## Next: 1.0, January 2027

1. **Rounding per client.** Some clients have contracts that bill in 6-minute steps, or always round down. Projects get an optional `roundingIncrement` and `roundingMode`, the export carries them on each entry, and the invoicer passes them to `billableLines` per client instead of the one setting it has today.
2. **More than one currency.** Agencies with clients abroad bill in EUR and GBP. Projects get a `currency`; amounts stay whole minor units; the invoicer makes one invoice per client and currency, and `formatCents` is called with the project's currency in emails and on the week page.
3. **CSV download of approved time.** Managers download a month of approved entries as CSV from the web app, built with `toCsv`, for agencies that do payroll from it.

## Later

- Weekly or fortnightly invoicing for retainer clients.
- Time off, so a week with leave can be submitted complete.
- `@quarterhour/timecalc` 2.0: drop Node 22 support.
