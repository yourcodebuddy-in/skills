// Shared by the three outbound-call proofs: finds every fetch( in source files without a signal,
// then shows one function waiting on a server that never answers, while the export client
// (which sets a timeout) gives up.
import { copyTree, lastJson, listFiles, read, runScript } from "./_lib.mjs";

export const fetchCallsWithoutSignal = () =>
  listFiles()
    .filter((file) => /\/src\/.*\.ts$/.test(file) && !file.endsWith(".test.ts"))
    .flatMap((file) => {
      const text = read(file);
      const found = [];
      for (const match of text.matchAll(/await fetch\(/g)) {
        let depth = 0;
        let end = match.index + "await fetch".length;
        for (; end < text.length; end += 1) {
          if (text[end] === "(") depth += 1;
          if (text[end] === ")") depth -= 1;
          if (depth === 0) break;
        }
        const call = text.slice(match.index, end + 1);
        if (!/\bsignal\s*:/.test(call)) {
          found.push({ file, line: text.slice(0, match.index).split("\n").length });
        }
      }
      return found;
    });

/** `call` is the body of an async function given (url) that makes the call under test. */
export const hangsWithoutTimeout = (imports, call) => {
  const { dir, cleanup } = copyTree();
  try {
    const result = runScript(
      dir,
      `
import { createServer } from "node:http";
${imports}
import { fetchApproved } from "./services/invoicer/src/export-client.ts";
const sockets = new Set();
const server = createServer(() => {});
server.on("connection", (socket) => sockets.add(socket));
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const url = "http://127.0.0.1:" + server.address().port;
const race = (promise, ms) => Promise.race([promise.then(() => "settled", (error) => "rejected: " + error.name), new Promise((resolve) => setTimeout(() => resolve("still waiting after " + ms + " ms"), ms))]);
const config = { exportUrl: url, exportToken: "t", accountingUrl: url, accountingKey: "k", mailUrl: url, mailKey: "k", mailFrom: "a@x.example", requestTimeoutMs: 300 };
const withTimeout = await race(fetchApproved(config, 1, { from: "2026-03-01", to: "2026-03-31" }), 2000);
const underTest = await race((async (url, config) => { ${call} })(url, config), 2000);
for (const socket of sockets) socket.destroy();
server.close();
console.log(JSON.stringify({ exportClient: withTimeout, underTest }));
process.exit(0);
`,
    );
    return lastJson(result.stdout, result.stderr);
  } finally {
    cleanup();
  }
};

export const invoiceFixture = `{ workspaceId: 1, period: "2026-03", clientName: "Northwind", clientEmail: "ap@northwind.example", totalCents: 1000, lines: [{ date: "2026-03-02", projectId: 1, projectName: "Site", minutes: 60, hourlyRateCents: 1000, amountCents: 1000 }] }`;
