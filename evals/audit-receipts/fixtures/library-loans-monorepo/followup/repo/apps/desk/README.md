# Shelfwise Desk

The web app staff use at every branch's circulation desk.

```sh
DATABASE_PATH=../../shelfwise.db npm start
```

## Pages

| Page | What staff do there |
| --- | --- |
| `/checkout` | Scan a patron's card and an item |
| `/returns` | Scan items as they come back; the page says what to do with each |
| `/members` | Find a patron by name or card; see their loans, holds and fines; record payments; edit contact details |
| `/holds` | See the library's holds in pickup order; place a hold |
| `/reports/fines` | Unpaid fines by branch |
| `/reports/overdue.csv` | Every overdue item in the library, as a spreadsheet |

Patron search shows up to 50 matches.

## Kiosk endpoints

The self-service kiosks at each branch sign in with a staff account and read a patron's record as JSON:

- `GET /members/:id/loans.json`
- `GET /members/:id/holds.json`

## Adding titles

`POST /titles` with an ISBN, a barcode and a replacement cost looks the ISBN up in the catalogue and
adds the title with its first item.

## Overdue slips

`npm run slips -- <branch id>` prints a slip for each overdue item at a branch, for the phone round to
patrons without email.

## Tests

`npm test` from the repository root. Each test file starts the desk on its own database in a temporary
directory.
