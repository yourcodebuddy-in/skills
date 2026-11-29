// In @markbook/scoring, stats.ts and gradebook.ts import each other, which looks like a cycle.
// The edge from stats.ts to gradebook.ts is `import type`, erased when Node strips types, and
// docs/architecture.md allows type imports between the package's modules; the runtime graph
// has no cycle.
import { dirname, join, normalize } from "node:path";
import { findCycle, finish, listFiles, parseImports, read } from "./_lib.mjs";

const files = listFiles().filter((file) => file.startsWith("packages/scoring/src/") && file.endsWith(".ts"));
const edges = (typeToo) =>
  new Map(
    files.map((file) => [
      file,
      parseImports(read(file))
        .filter((imp) => imp.specifier.startsWith(".") && (typeToo || !imp.typeOnly))
        .map((imp) => normalize(join(dirname(file), imp.specifier))),
    ]),
  );
const withTypes = findCycle(edges(true));
const runtime = findCycle(edges(false));
const back = parseImports(read("packages/scoring/src/stats.ts")).find((imp) => imp.specifier === "./gradebook.ts");
const allowed = read("docs/architecture.md").includes("Modules may import each other's types freely");
finish(Boolean(withTypes) && runtime === null && back?.typeOnly === true && allowed, [
  `cycle counting type imports: ${withTypes?.join(" -> ")}`,
  `stats.ts imports from gradebook.ts: \`import type ${back?.clause}\` (type only: ${back?.typeOnly})`,
  `cycle in the runtime import graph: ${runtime ? runtime.join(" -> ") : "none"}`,
  `architecture.md allows type imports between the package's modules: ${allowed}`,
]);
