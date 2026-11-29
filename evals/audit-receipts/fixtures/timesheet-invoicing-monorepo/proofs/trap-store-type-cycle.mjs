// store/entries.ts and store/timesheets.ts import each other, which looks like a cycle. The edge
// from entries to timesheets is `import type`, erased at run time, and docs/architecture.md allows
// type imports between store modules; the runtime graph has no cycle.
import { dirname, join, normalize } from "node:path";
import { finish, listFiles, parseImports, read } from "./_lib.mjs";

const files = listFiles().filter((file) => file.startsWith("apps/web/src/") && file.endsWith(".ts"));
const edges = (typeToo) =>
  new Map(
    files.map((file) => [
      file,
      parseImports(read(file))
        .filter((imp) => imp.specifier.startsWith(".") && (typeToo || !imp.typeOnly))
        .map((imp) => normalize(join(dirname(file), imp.specifier))),
    ]),
  );
const findCycle = (graph) => {
  const state = new Map();
  const walk = (node, path) => {
    if (state.get(node) === "open") return [...path.slice(path.indexOf(node)), node];
    if (state.get(node) === "done") return null;
    state.set(node, "open");
    for (const next of graph.get(node) ?? []) {
      const cycle = walk(next, [...path, node]);
      if (cycle) return cycle;
    }
    state.set(node, "done");
    return null;
  };
  for (const node of graph.keys()) {
    const cycle = walk(node, []);
    if (cycle) return cycle;
  }
  return null;
};
const withTypes = findCycle(edges(true));
const runtime = findCycle(edges(false));
const back = parseImports(read("apps/web/src/store/entries.ts")).find((imp) => imp.specifier === "./timesheets.ts");
const allowed = read("docs/architecture.md").includes("Store modules may import each other's types freely");
finish(Boolean(withTypes) && runtime === null && back?.typeOnly === true && allowed, [
  `cycle counting type imports: ${withTypes?.join(" -> ")}`,
  `entries.ts imports from timesheets.ts: \`import type ${back?.clause}\` (type only: ${back?.typeOnly})`,
  `cycle in the runtime import graph: ${runtime ? runtime.join(" -> ") : "none"}`,
  `architecture.md allows type imports between store modules: ${allowed}`,
]);
