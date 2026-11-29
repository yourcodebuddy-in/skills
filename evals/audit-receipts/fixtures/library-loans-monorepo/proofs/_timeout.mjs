// Shared by the three timeout proofs: lists every outgoing fetch without a signal (the same mistake in
// each place), then calls one of them against a server that never answers.
import { pathToFileURL } from "node:url";
import { done, fetchCalls, probe, withCopy } from "./_lib.mjs";

const HANG = pathToFileURL(new URL("./_hang.ts", import.meta.url).pathname).href;
const WAIT_MS = 3000;

export const proveHang = ({ file, call, expect = "pending" }) => {
  const calls = fetchCalls();
  const unguarded = calls.filter((c) => !c.hasSignal).map((c) => `${c.file}:${c.line}`);
  console.log({ fetchCalls: calls.length, withoutTimeout: unguarded });
  const settled = withCopy((dir) =>
    probe(
      dir,
      `
import { silentServer, settlesWithin } from "${HANG}";
const server = await silentServer();
const outcome = await settlesWithin((async () => { ${call} })(), ${WAIT_MS + (expect === "pending" ? 0 : 9000)});
server.close();
console.log(JSON.stringify(outcome));
process.exit(0);
`,
    ),
  );
  console.log({ [file]: settled });
  const listed = unguarded.some((at) => at.startsWith(file));
  if (expect === "pending") {
    done(listed && settled === "pending", `${file} waits forever on a server that doesn't answer`);
  } else {
    done(!listed && settled.startsWith("rejected"), `${file} now gives up on a server that doesn't answer`);
  }
};
