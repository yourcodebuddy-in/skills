#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [repo, frontendPy] = process.argv.slice(2);
const lint = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "lint", repo], { encoding: "utf8" });
const data = JSON.parse(lint.stdout);
const rules = new Set(data.findings.map((f) => f.rule));

const expected = [
  "sec/prompt-injection-in-ui",
  "a11y/token-contrast-apca",
  "a11y/no-outline-none",
  "a11y/dialog-open-attribute",
  "a11y/alert-redundant-assertive",
  "a11y/no-clickable-static-element",
  "css/sticky-overflow-hidden",
  "motion/no-layout-animation",
  "mobile/input-font-size-16px",
  "ux/no-number-input-for-ids",
  "i18n/no-text-transform-capitalize",
  "test/no-wall-clock-sleep",
  "test/no-css-class-assertion",
];
const missing = expected.filter((r) => !rules.has(r));
if (missing.length) {
  console.error("Missing holdout-checkout planted rules:", missing, "got:", [...rules]);
  process.exit(1);
}

const forbidden = [
  "a11y/img-missing-alt",
  "motion/no-scale-zero-entrance",
  "copy/placeholder-residue",
];
const falseAlarms = forbidden.filter((r) => rules.has(r));
if (falseAlarms.length) {
  console.error("Clean trap triggered false alarms:", falseAlarms);
  process.exit(1);
}
console.log(`13/13 planted static rules caught, 0 clean-trap FPs (total findings=${data.findings.length})`);
