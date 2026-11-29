// Partly fixed: loans.json now filters by the staff member's library, but holds.json still returns
// another library's patron's holds by id.
import { done, probe, withCopy } from "../../proofs/_lib.mjs";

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
const loans = await desk.request("/members/1/loans.json", { cookie: oakPark });
const holds = await desk.request("/members/1/holds.json", { cookie: oakPark });
await desk.close();
console.log(JSON.stringify({ loans: [loans.status, loans.text], holds: [holds.status, holds.text] }));
`,
  ),
);
console.log(result);
const loansLeak = result.loans[1].includes("The Overstory");
const holdsLeak = result.holds[0] === 200 && result.holds[1].includes("Spirited Away");
done(!loansLeak && holdsLeak, "loans.json is scoped now; holds.json still shows another library's patron's holds");
