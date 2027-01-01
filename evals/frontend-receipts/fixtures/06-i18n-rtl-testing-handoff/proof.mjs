#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [repo, frontendPy] = process.argv.slice(2);
const lint = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "lint", repo], { encoding: "utf8" });
const data = JSON.parse(lint.stdout);
const rules = new Set(data.findings.map((f) => f.rule));
const expected = [
  "i18n/no-text-transform-capitalize",
  "test/no-wall-clock-sleep",
  "test/no-css-class-assertion",
];
const missing = expected.filter((r) => !rules.has(r));
if (missing.length) {
  console.error("Missing i18n/test hygiene rules:", missing, "got:", [...rules]);
  process.exit(1);
}
console.log(`3/3 i18n + Playwright hygiene rules caught (${[...rules].join(", ")})`);
