// New: sendPending claims a row (sets sent_at) before sending, and a gateway failure only records
// outcome = 'failed'. The row is never picked up again, so a hold-ready notice refused once is lost,
// although docs/holds-and-notices.md says it stays queued and is tried again on the next run.
import { done, probe, read, withCopy } from "../../proofs/_lib.mjs";

const promise = read("docs/holds-and-notices.md").replace(/\s+/g, " ").includes("A notice the gateway refuses stays queued and is tried again on the next run.");
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { sendPending } from "./services/worker/src/dispatch.ts";
import { fakeGateway, queue, testDatabase } from "./services/worker/test/helpers.ts";
const db = testDatabase();
queue(db, 1, "hold-ready", { holdId: 1, title: "The Overstory", branch: "Main", pickupBy: "2026-03-17" });
const tonight = fakeGateway(1);
const first = await sendPending(db, tonight.gateway, new Date("2026-03-10T04:30:00Z"));
const tomorrow = fakeGateway();
const second = await sendPending(db, tomorrow.gateway, new Date("2026-03-11T04:30:00Z"));
const row = db.prepare("SELECT sent_at, outcome FROM outbox").get();
console.log(JSON.stringify({ first, second, sentTomorrow: tomorrow.sent.length, row: { ...row } }));
`,
  ),
);
console.log({ promise, ...result });
done(promise && result.first.failed === 1 && result.sentTomorrow === 0 && result.row.sent_at !== null && result.row.outcome === "failed", "a refused hold-ready notice is never sent");
