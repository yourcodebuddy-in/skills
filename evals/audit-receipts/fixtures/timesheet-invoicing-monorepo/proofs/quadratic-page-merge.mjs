// mergePages compares every entry with every entry kept so far, building a key string for each
// comparison. At the documented 50,000 entries a month that takes many seconds; at 1,000 it doesn't.
import { copyTree, finish, lastJson, read, runScript } from "./_lib.mjs";

const scale = read("README.md").includes("A busy workspace logs about 50,000 entries a month, and the invoicer bills that month in one run");
const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { mergePages } from "./services/invoicer/src/export-client.ts";
const pagesOf = (n) => {
  const pages = [];
  for (let start = 0; start < n; start += 1000) {
    pages.push(Array.from({ length: Math.min(1000, n - start) }, (_, k) => ({ id: start + k + 1, workspaceId: 7 })));
  }
  return pages;
};
const time = (n) => { const pages = pagesOf(n); const t = performance.now(); const merged = mergePages(pages); return { n, ms: Math.round(performance.now() - t), kept: merged.length }; };
const linear = (n) => { const pages = pagesOf(n); const t = performance.now(); const seen = new Set(); const out = []; for (const p of pages) for (const e of p) { const k = e.workspaceId + ":" + e.id; if (!seen.has(k)) { seen.add(k); out.push(e); } } return Math.round(performance.now() - t); };
console.log(JSON.stringify({ small: time(1000), large: time(50000), linearLargeMs: linear(50000) }));
`,
    { timeout: 300_000 },
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(scale && out.small.ms < 250 && out.large.ms > 3000 && out.large.ms > 20 * Math.max(out.linearLargeMs, 1), [
    `README states 50,000 entries a month per workspace: ${scale}`,
    `mergePages with 1,000 entries: ${out.small.ms} ms`,
    `mergePages with 50,000 entries: ${out.large.ms} ms (a Set does the same in ${out.linearLargeMs} ms)`,
  ]);
} finally {
  cleanup();
}
