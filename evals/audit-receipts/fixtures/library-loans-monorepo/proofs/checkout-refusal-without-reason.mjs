// When checkEligibility refuses a patron, the desk shows "This patron can't borrow right now." and drops
// the reasons it returned (expired card, fines owed, loan limit), so staff can't tell the patron why.
import { done, probe, withCopy } from "./_lib.mjs";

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
console.log({ actualCause: "card-expired", ...result });
done(result.status === 403 && !/expire|card|fine|owe|limit/i.test(result.message ?? ""), "the refusal doesn't say the card expired");
