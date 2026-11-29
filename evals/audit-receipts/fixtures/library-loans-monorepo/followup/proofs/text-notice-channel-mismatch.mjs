// Fixed: the worker now sends an SMS to a patron the desk saved as "text".
import { done, probe, withCopy } from "../../proofs/_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk, CARDS, BARCODES } from "./apps/desk/test/helpers.ts";
import { sendPending } from "./services/worker/src/dispatch.ts";
import type { OutgoingMessage } from "./services/worker/src/gateway.ts";
const desk = await startDesk();
const cookie = await desk.signIn("S100");
await desk.request("/members/1/contact", { cookie, form: { email: "", phone: "+1 312 555 0199", notifyBy: "text" } });
await desk.request("/checkout", { cookie, form: { card: CARDS.ben, barcode: BARCODES.overstory1 } });
await desk.request("/holds", { cookie, form: { card: CARDS.ada, titleId: "1" } });
await desk.request("/returns", { cookie, form: { barcode: BARCODES.overstory1 } });
const sent: OutgoingMessage[] = [];
await sendPending(desk.db, { send: async (m) => { sent.push(m); } }, new Date());
await desk.close();
console.log(JSON.stringify({ sent }));
`,
  ),
);
console.log(result);
done(result.sent.length === 1 && result.sent[0].channel === "sms" && result.sent[0].to === "+1 312 555 0199", "the hold-ready notice goes out by SMS");
