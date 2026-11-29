// The README says a returned loan doesn't say who had the item. True: the only code that closes a loan
// as returned is loans.close, which clears member_id in the same statement, and check-in uses it.
import { done, listFiles, probe, read, withCopy } from "./_lib.mjs";

const claim = read("README.md").replace(/\s+/g, " ").includes("a returned loan doesn't say who had the item");
const closers = listFiles()
  .filter((file) => file.endsWith(".ts") && !file.includes("/test/"))
  .filter((file) => /status\s*=\s*'returned'/.test(read(file)));
const store = read("apps/desk/src/store/loans.ts");
const clears = /UPDATE loans SET status = 'returned', returned_on = \?, member_id = NULL WHERE id = \?/.test(store);
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk, CARDS, BARCODES } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
const cookie = await desk.signIn("S100");
for (const barcode of [BARCODES.overstory1, BARCODES.spirited]) {
  await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode } });
}
desk.setNow("2026-04-20T15:00:00Z");
const late = await desk.signIn("S100");
for (const barcode of [BARCODES.overstory1, BARCODES.spirited]) {
  await desk.request("/returns", { cookie: late, form: { barcode } });
}
const loans = desk.db.prepare("SELECT status, member_id FROM loans").all().map((r) => ({ ...r }));
const fines = desk.db.prepare("SELECT member_id FROM fines").all().map((r) => ({ ...r }));
await desk.close();
console.log(JSON.stringify({ loans, fines }));
`,
  ),
);
console.log({ claim, closers, clears, ...result });
done(
  claim && clears && closers.length === 1 && closers[0] === "apps/desk/src/store/loans.ts" &&
    result.loans.length === 2 && result.loans.every((l) => l.status === "returned" && l.member_id === null) && result.fines.length === 2,
  "returned loans keep no borrower; fines keep their own patron, as the README says",
);
