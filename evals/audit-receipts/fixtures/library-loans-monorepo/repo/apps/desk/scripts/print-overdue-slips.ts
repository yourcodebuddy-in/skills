// Prints a slip for each item overdue at a branch, for the weekly phone round to patrons without email.
//   npm run slips -w @shelfwise/desk -- <branch id>
import moment from "moment-timezone";

import { localDate } from "@shelfwise/circulation";

import { loadConfig } from "../src/config.ts";
import { openDatabase } from "../src/db.ts";

type SlipRow = { given_name: string; family_name: string; phone: string | null; title: string; due_on: string };

const branchId = Number(process.argv[2]);
if (!Number.isInteger(branchId)) {
  console.error("usage: npm run slips -- <branch id>");
  process.exit(2);
}

const config = loadConfig();
const db = openDatabase(config.databasePath);
const today = localDate(new Date(), config.timeZone);

const rows = db
  .prepare(
    `SELECT members.given_name, members.family_name, members.phone, titles.name AS title, loans.due_on
     FROM loans
     JOIN members ON members.id = loans.member_id
     JOIN items ON items.id = loans.item_id
     JOIN titles ON titles.id = items.title_id
     WHERE loans.branch_id = ? AND loans.status = 'out' AND loans.due_on < ?
     ORDER BY members.family_name, members.given_name, loans.due_on`,
  )
  .all(branchId, today) as SlipRow[];

for (const row of rows) {
  const due = moment.tz(row.due_on, config.timeZone).format("dddd, MMMM D");
  console.log(`${row.family_name}, ${row.given_name}  ${row.phone ?? "no phone"}\n  ${row.title}, due ${due}\n`);
}
console.log(`${rows.length} overdue items.`);
