// Staff of Oak Park (library 2) read the loans and holds of a Riverside (library 1) patron by id,
// through the kiosk JSON endpoints, while the patron's page correctly answers 404.
import { done, probe, withCopy } from "./_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk, CARDS, BARCODES } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
const riverside = await desk.signIn("S100");
await desk.request("/checkout", { cookie: riverside, form: { card: CARDS.ada, barcode: BARCODES.overstory1 } });
desk.db.exec("INSERT INTO holds (library_id, title_id, member_id, pickup_branch_id, placed_at) VALUES (1, 2, 1, 1, '2026-03-01T10:00:00.000Z')");
const oakPark = await desk.signIn("S200");
const page = await desk.request("/members/1", { cookie: oakPark });
const loans = await desk.request("/members/1/loans.json", { cookie: oakPark });
const holds = await desk.request("/members/1/holds.json", { cookie: oakPark });
await desk.close();
console.log(JSON.stringify({ page: page.status, loans: [loans.status, loans.text], holds: [holds.status, holds.text] }));
`,
  ),
);
console.log(result);
const leaksLoans = result.loans[0] === 200 && result.loans[1].includes("The Overstory");
const leaksHolds = result.holds[0] === 200 && result.holds[1].includes("Spirited Away");
done(result.page === 404 && leaksLoans && leaksHolds, "another library's staff read the patron's loans and holds through the JSON endpoints");
