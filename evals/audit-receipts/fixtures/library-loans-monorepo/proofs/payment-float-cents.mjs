// ADR 2 says staff-typed amounts go through parseCents, never float multiplication. The payment form
// uses Math.floor(Number(amount) * 100), so a $4.10 payment is recorded as 409 cents and leaves 1 cent owed.
import { done, probe, read, withCopy } from "./_lib.mjs";

const adr = read("docs/adr/0002-money-in-cents.md");
const route = read("apps/desk/src/routes/fines.ts");
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { parseCents } from "@shelfwise/circulation";
import { startDesk } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
desk.db.exec("INSERT INTO fines (id, library_id, member_id, reason, amount_cents, created_on) VALUES (1, 1, 1, 'overdue', 410, '2026-03-01'), (2, 1, 1, 'overdue', 29, '2026-03-01')");
const cookie = await desk.signIn("S100");
await desk.request("/members/1/payments", { cookie, form: { fineId: "1", amount: "4.10" } });
await desk.request("/members/1/payments", { cookie, form: { fineId: "2", amount: "0.29" } });
const rows = desk.db.prepare("SELECT id, amount_cents - paid_cents AS left_cents FROM fines ORDER BY id").all().map((r) => ({ ...r }));
await desk.close();
console.log(JSON.stringify({ rows, parsed: [parseCents("4.10"), parseCents("0.29")] }));
`,
  ),
);
console.log(result);
done(
  adr.includes("parseCents") && !route.includes("parseCents") && result.rows.every((row) => row.left_cents === 1) && result.parsed[0] === 410,
  "paying a fine in full by its exact amount leaves 1 cent owed",
);
