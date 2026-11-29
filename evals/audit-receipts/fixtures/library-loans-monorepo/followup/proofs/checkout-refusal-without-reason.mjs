// Fixed: the refusal now names each reason checkEligibility gave.
import { done, probe, withCopy } from "../../proofs/_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk, CARDS, BARCODES } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
desk.db.exec("UPDATE members SET card_expires_on = '2026-01-31' WHERE id = 1");
const cookie = await desk.signIn("S100");
const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode: BARCODES.overstory1 } });
await desk.close();
console.log(JSON.stringify({ status: response.status, message: response.text.match(/role="status">(.*?)<\\/p>/)?.[1] }));
`,
  ),
);
console.log(result);
done(result.status === 403 && /card has expired/.test(result.message ?? ""), "the refusal says the card expired");
