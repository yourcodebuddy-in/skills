// New: the test "a patron who chose text at the desk gets an SMS" asserts that every message sent was
// an SMS, which is true when nothing is sent. With the "text" case removed from dispatch.ts the patron
// gets nothing and the whole dispatch test file still passes.
import { done, patch, probe, runTests, withCopy } from "../../proofs/_lib.mjs";

const result = withCopy((dir) => {
  patch(dir, "services/worker/src/dispatch.ts", '    case "text":\n', "");
  const tests = runTests(dir, ["services/worker/test/dispatch.test.ts"]);
  const broken = probe(
    dir,
    `
import { sendPending } from "./services/worker/src/dispatch.ts";
import { fakeGateway, queue, testDatabase } from "./services/worker/test/helpers.ts";
const db = testDatabase();
db.exec("UPDATE members SET notify_by = 'text' WHERE id = 2");
const { gateway, sent } = fakeGateway();
queue(db, 2, "hold-ready", { holdId: 1, title: "The Overstory", branch: "Main", pickupBy: "2026-03-17" });
const counts = await sendPending(db, gateway, new Date());
console.log(JSON.stringify({ counts, sent: sent.length }));
`,
  );
  return { testsPass: tests.ok, broken };
});
console.log(result);
done(result.testsPass && result.broken.sent === 0 && result.broken.counts.skipped === 1, "the test passes with text notices broken again");
