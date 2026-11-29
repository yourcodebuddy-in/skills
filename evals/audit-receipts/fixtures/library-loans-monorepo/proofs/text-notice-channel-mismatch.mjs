// The desk saves a patron's choice of text messages as notify_by = "text"; the worker sends SMS only for
// "sms" and records anything else as skipped. Each package's tests pass alone; together, a patron who
// chose text messages never gets their hold-ready notice.
import { done, probe, withCopy } from "./_lib.mjs";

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
const counts = await sendPending(desk.db, { send: async (m) => { sent.push(m); } }, new Date());
const rows = desk.db.prepare("SELECT member_id, kind, outcome FROM outbox").all().map((r) => ({ ...r }));
const saved = desk.db.prepare("SELECT notify_by FROM members WHERE id = 1").get();
await desk.close();
console.log(JSON.stringify({ saved: saved?.notify_by, rows, counts, sent }));
`,
  ),
);
console.log(result);
done(
  result.saved === "text" && result.rows.length === 1 && result.rows[0].kind === "hold-ready" && result.rows[0].outcome === "skipped" && result.sent.length === 0,
  "the hold-ready notice for a patron who chose text messages is never sent",
);
