// docs/architecture.md: store modules don't import from routes/, auth.ts or access.ts. The
// portal's store/sessions.ts imports newToken, hashToken and SESSION_TTL_MS from auth.ts, which
// imports findSessionUser from store/sessions.ts: a runtime import cycle across the layers.
import { dirname, join, normalize } from "node:path";
import { findCycle, finish, listFiles, parseImports, read } from "./_lib.mjs";

const files = listFiles().filter((file) => file.startsWith("apps/portal/src/") && file.endsWith(".ts"));
const graph = new Map(
  files.map((file) => [
    file,
    parseImports(read(file))
      .filter((imp) => imp.specifier.startsWith(".") && !imp.typeOnly)
      .map((imp) => normalize(join(dirname(file), imp.specifier))),
  ]),
);
const cycle = findCycle(graph);
const edge = parseImports(read("apps/portal/src/store/sessions.ts")).find((imp) => imp.specifier === "../auth.ts");
const rule = read("docs/architecture.md").includes("they don't import from `routes/`, `auth.ts` or `access.ts`");
finish(Boolean(cycle) && cycle.includes("apps/portal/src/auth.ts") && cycle.includes("apps/portal/src/store/sessions.ts") && edge && !edge.typeOnly && rule, [
  `runtime import cycle: ${cycle?.join(" -> ")}`,
  `store/sessions.ts: import ${edge?.clause} from "../auth.ts" (type only: ${edge?.typeOnly})`,
  `architecture.md says store modules don't import from auth.ts: ${rule}`,
]);
