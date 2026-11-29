// When the catalogue call fails after the lost-item fine is inserted, the runner's retry (or the next
// night's run) bills the same loan again and queues a second notice: nothing marks the loan first or
// wraps the work in a transaction.
import { done, probe, withCopy } from "./_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { runNightly } from "./services/worker/src/run.ts";
import { context, testDatabase } from "./services/worker/test/helpers.ts";
let calls = 0;
const catalogue = createServer((req, res) => { calls += 1; res.writeHead(calls === 1 ? 503 : 204).end(); });
await new Promise<void>((resolve) => catalogue.listen(0, "127.0.0.1", resolve));
const db = testDatabase();
db.exec("INSERT INTO loans (id, library_id, branch_id, item_id, member_id, checked_out_on, due_on) VALUES (1, 1, 1, 1, 1, '2026-01-12', '2026-02-02')");
const [run] = await runNightly(context(db, { catalogUrl: "http://127.0.0.1:" + (catalogue.address() as AddressInfo).port }), ["bill-lost-items"]);
catalogue.close();
const fines = db.prepare("SELECT loan_id, amount_cents FROM fines").all().map((row) => ({ ...row }));
const notices = db.prepare("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'lost-billed'").get();
console.log(JSON.stringify({ run, fines, notices: notices?.n }));
`,
  ),
);
console.log(result);
done(
  result.run.ok && result.run.attempts === 2 && result.fines.length === 2 && result.fines.every((f) => f.loan_id === 1) && result.notices === 2,
  "one lost loan was charged twice and its patron queued two lost-item notices",
);
