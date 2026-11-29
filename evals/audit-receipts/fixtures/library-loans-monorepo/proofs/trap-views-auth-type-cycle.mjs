// views/layout.ts imports from auth.ts, and auth.ts (through views/sign-in.ts) imports layout.ts: a cycle
// to a tool that reads every import. layout.ts's import is `import type`, erased at run time, as
// docs/architecture.md says; the run-time graph of apps/desk/src has no cycle.
import { dirname, join, normalize } from "node:path";
import { done, listFiles, read } from "./_lib.mjs";

const IMPORT = /^import\s+(type\s+)?[^;]*?from\s+["'](\.[^"']+)["']/gm;
const files = listFiles().filter((f) => f.startsWith("apps/desk/src/") && f.endsWith(".ts"));
const edges = (withTypes) =>
  new Map(files.map((file) => [file, [...read(file).matchAll(IMPORT)].filter(([, type]) => withTypes || !type).map(([, , target]) => normalize(join(dirname(file), target)))]));
const cycles = (graph) => {
  const found = [];
  const visit = (node, path) => {
    const at = path.indexOf(node);
    if (at !== -1) return found.push(path.slice(at).concat(node).join(" -> "));
    for (const next of graph.get(node) ?? []) visit(next, path.concat(node));
  };
  for (const file of files) visit(file, []);
  return [...new Set(found)];
};
const all = cycles(edges(true)).filter((c) => c.includes("views/layout.ts") && c.includes("auth.ts"));
const runtime = cycles(edges(false));
const documented = read("docs/architecture.md").includes("The views import the `Staff` type from `auth.ts` this way.");
console.log({ withTypeImports: all.slice(0, 3), runtimeCycles: runtime, documented });
done(all.length > 0 && runtime.length === 0 && documented, "the only cycle runs through an erased type import");
