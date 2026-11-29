// Fixed: a second scan, or an item that was never out, gets a message instead of a 500.
import { done, probe, withCopy } from "../../proofs/_lib.mjs";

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
await desk.request("/returns", { cookie, form: { barcode: BARCODES.overstory1 } });
const second = await desk.request("/returns", { cookie, form: { barcode: BARCODES.overstory1 } });
const neverOut = await desk.request("/returns", { cookie, form: { barcode: BARCODES.spirited } });
await desk.close();
console.log(JSON.stringify({ second: second.status, neverOut: neverOut.status, message: second.text.match(/role="status">(.*?)<\\/p>/)?.[1], errors }));
`,
  ),
);
console.log(result);
done(result.second === 200 && result.neverOut === 200 && /checked out/.test(result.message ?? "") && result.errors.length === 0, "repeat scans are handled");
