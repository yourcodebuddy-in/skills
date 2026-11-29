// docs/architecture.md: imports go routes -> services -> store -> db, and a store module never imports from
// services/. store/claims.ts imports notifyApprovers from services/notifications.ts, which imports
// getClaimById from store/claims.ts: an upward edge and an import cycle.
import { dirname, join, normalize } from "node:path";
import { check, projectFiles, read } from "./lib.mjs";

const IMPORT = /^import\s+(type\s+)?[^"']*?from\s+["'](\.[^"']+)["']/gm;
const edges = [];
for (const file of projectFiles().filter((f) => f.startsWith("services/api/src/") && f.endsWith(".ts"))) {
  for (const match of read(file).matchAll(IMPORT)) {
    if (!match[1]) {
      edges.push([file, normalize(join(dirname(file), match[2]))]);
    }
  }
}
const has = (from, to) => edges.some(([a, b]) => a === from && b === to);
const rule = read("docs/architecture.md");
check(rule.includes("A store module never imports from `services/` or `routes/`"), "the architecture doc states the rule");
const up = edges.filter(([a, b]) => a.includes("/store/") && (b.includes("/services/") || b.includes("/routes/")));
console.log("store -> services/routes edges:", up);
check(has("services/api/src/store/claims.ts", "services/api/src/services/notifications.ts"), "store/claims.ts imports services/notifications.ts");
check(has("services/api/src/services/notifications.ts", "services/api/src/store/claims.ts"), "services/notifications.ts imports store/claims.ts: a runtime cycle");
