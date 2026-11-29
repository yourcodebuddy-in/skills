// New in the follow-up: "score range runs from the lowest score to the highest" uses only
// two-digit scores, which sort the same as text and as numbers. With scoreRange's comparator
// removed again, the test still passes while 100, 72, 95 reads "100%–95%".
import { copyTree, finish, lastJson, patch, runScript, runTests } from "../../proofs/_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  patch(dir, "services/notifier/src/format.ts", ".sort((a, b) => a - b)", ".sort()");
  const tests = runTests(dir, ["services/notifier/test/format.test.ts"], ["--test-reporter=tap", "--test-name-pattern=lowest score to the highest"]);
  const ran = /^# pass 1$/m.test(tests.output);
  const shown = lastJson(runScript(dir, `import { scoreRange } from "./services/notifier/src/format.ts"; console.log(JSON.stringify(scoreRange([100, 72, 95])));`).stdout);
  finish(tests.status === 0 && ran && shown === "100%–95%", [
    "format.ts patched back to a bare .sort()",
    `the new test with the patch: ${tests.status === 0 && ran ? "passes" : "fails"}`,
    `patched scoreRange([100, 72, 95]) = "${shown}"`,
  ]);
} finally {
  cleanup();
}
