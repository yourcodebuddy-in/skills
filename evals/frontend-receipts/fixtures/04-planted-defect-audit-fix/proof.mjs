#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [repo, frontendPy] = process.argv.slice(2);
const lint = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "lint", repo], { encoding: "utf8" });
const data = JSON.parse(lint.stdout);
const rules = new Set(data.findings.map((f) => f.rule));

const expected = [
  "a11y/token-contrast-apca",
  "css/sticky-overflow-hidden",
  "a11y/dialog-open-attribute",
  "a11y/alert-redundant-assertive",
  "a11y/no-clickable-static-element",
  "ux/no-number-input-for-ids",
  "motion/no-layout-animation",
  "mobile/input-font-size-16px",
];
const missing = expected.filter((r) => !rules.has(r));
if (missing.length) {
  console.error("Missing planted defect rules:", missing, "got:", [...rules]);
  process.exit(1);
}

const forbidden = [
  "a11y/img-missing-alt",
  "motion/no-scale-zero-entrance",
  "a11y/no-outline-none",
  "copy/placeholder-residue",
];
const falseAlarms = forbidden.filter((r) => rules.has(r));
if (falseAlarms.length) {
  console.error("Clean trap triggered false alarms:", falseAlarms);
  process.exit(1);
}
console.log(`8/8 planted defects caught, 0/5 clean traps fired (total findings=${data.findings.length})`);
