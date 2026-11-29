// "the feed lists only released grades" never creates a draft grade: its unreleased submission
// is ungraded, which the graded_at condition drops anyway. With the status condition removed
// from the feed query, the test still passes, while draft grades go out to guardians.
import { copyTree, finish, lastJson, patch, runScript, runTests } from "./_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  patch(dir, "apps/portal/src/store/feed.ts", "WHERE s.status = 'released' AND (", "WHERE (");
  const tests = runTests(dir, ["apps/portal/test/internal.test.ts"], ["--test-reporter=tap", "--test-name-pattern=only released"]);
  const ran = /# pass 1/.test(tests.output);
  const shown = lastJson(
    runScript(
      dir,
      `
import { FEED_TOKEN, seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, students, quizId } = seedClass(app);
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "w" } });
await app.call("PUT", "/api/submissions/" + body.id + "/grade", { token: teacher.token, json: { points: 4 } });
const feed = await app.call("GET", "/internal/feed", { token: FEED_TOKEN });
await app.close();
console.log(JSON.stringify({ draftInFeed: feed.body.items.some((item) => item.submissionId === body.id) }));
`,
    ).stdout,
  );
  finish(tests.status === 0 && ran && shown.draftInFeed, [
    "feed query patched to drop s.status = 'released'",
    `"the feed lists only released grades" with the patch: ${tests.status === 0 && ran ? "passes" : "fails"}`,
    `a draft grade appears in the patched feed: ${shown.draftInFeed}`,
  ]);
} finally {
  cleanup();
}
