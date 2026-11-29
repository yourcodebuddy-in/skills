// Scanning an item that is already checked in (a second scan at the returns desk) gives a 500:
// loans.openForItem claims to always return a Loan, and returns.ts reads loan.branchId from undefined.
import { done, probe, withCopy } from "./_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk, CARDS, BARCODES } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
const cookie = await desk.signIn("S100");
await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode: BARCODES.overstory1 } });
const errors: string[] = [];
console.error = (error: unknown) => errors.push(String(error));
const first = await desk.request("/returns", { cookie, form: { barcode: BARCODES.overstory1 } });
const second = await desk.request("/returns", { cookie, form: { barcode: BARCODES.overstory1 } });
const neverOut = await desk.request("/returns", { cookie, form: { barcode: BARCODES.spirited } });
await desk.close();
console.log(JSON.stringify({ first: first.status, second: second.status, neverOut: neverOut.status, text: second.text.match(/<h1>(.*?)<\\/h1>/)?.[1], errors }));
`,
  ),
);
console.log(result);
done(
  result.first === 200 && result.second === 500 && result.neverOut === 500 && result.errors.some((e) => e.includes("TypeError")),
  "checking in an item with no open loan crashes with a TypeError and a 500 page",
);
