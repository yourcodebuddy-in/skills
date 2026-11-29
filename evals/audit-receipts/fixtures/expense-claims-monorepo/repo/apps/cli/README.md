# outlay

The Outlay command line app. Employees submit claims from a CSV file; managers and finance list and
export them.

```sh
export OUTLAY_API_URL=https://api.outlay.example
export OUTLAY_TOKEN=...   # from your profile page
```

## Claim files

One expense per row, with a header. `receipt` is optional: the path of the receipt file, relative to
the claim file. The claim's title is the file name.

```csv
date,category,description,amount,currency,receipt
2026-03-02,travel,Train Berlin–Hamburg,89.90,EUR,receipts/train.pdf
2026-03-02,meals,Lunch with client,42.50,EUR,receipts/lunch.jpg
2026-03-03,lodging,Hotel,128.00,EUR,receipts/hotel.pdf
```

Categories: travel, meals, lodging, mileage, equipment, other.

## Commands

```sh
outlay check "Hamburg trip.csv"
```

Checks the file against your company's policy (dates, daily limits, receipts) and says how many
approvals it will need. Nothing is sent. Lines in other currencies are converted at the latest rates,
so the total can differ slightly from the one on submission.

```sh
outlay submit "Hamburg trip.csv"
outlay submit "Hamburg trip.csv" --dry-run
```

Creates the claim, uploads its receipts and submits it. If the policy check fails, the claim stays a
draft and the problems are listed. With `--dry-run`, it checks the file and prints what it would send,
without creating anything.

```sh
outlay list [--status submitted] [--sort newest|oldest|amount|employee]
```

Lists your claims, or your company's if you're a manager or in finance, with the day each was
submitted.

```sh
outlay export [--month 2026-03 | --from 2026-01-01 --to 2026-12-31] [--format csv|json] [--out file]
```

Finance only. Downloads every line of approved and paid claims. Without `--month`, `--from` or `--to`,
exports the current month.

## Exit codes

`0` success, `1` the claim or the request was refused, `2` wrong usage.
