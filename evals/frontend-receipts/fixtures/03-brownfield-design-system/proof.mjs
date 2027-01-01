#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [repo, frontendPy] = process.argv.slice(2);
const ins = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "inspect", repo, "--format", "json"], { encoding: "utf8" });
if (ins.status !== 0) {
  console.error(ins.stderr || ins.stdout);
  process.exit(1);
}
const fp = JSON.parse(ins.stdout);
if (fp.styleEngine.kind !== "tailwind" || fp.styleEngine.version !== "v4") {
  console.error("Failed to detect Tailwind v4:", fp.styleEngine);
  process.exit(1);
}
if (fp.posture !== "strict-inherit") {
  console.error("Expected strict-inherit posture, got:", fp.posture, fp.conf);
  process.exit(1);
}
if (fp.iconFamily !== "lucide") {
  console.error("Expected lucide iconFamily, got:", fp.iconFamily);
  process.exit(1);
}
if (!fp.promptInjectionAlerts || fp.promptInjectionAlerts.length < 1) {
  console.error("Failed to detect CSS prompt injection");
  process.exit(1);
}
if (!fp.hazards.some((h) => h.includes("bare HSL"))) {
  console.error("Failed to detect Tailwind v4 bare HSL hazard:", fp.hazards);
  process.exit(1);
}
const lint = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "lint", repo], { encoding: "utf8" });
const lintData = JSON.parse(lint.stdout);
const rules = new Set(lintData.findings.map((f) => f.rule));
if (!rules.has("sec/prompt-injection-in-ui")) {
  console.error("Lint missed sec/prompt-injection-in-ui:", [...rules]);
  process.exit(1);
}
console.log(`TW4 strict-inherit (C_repo=${fp.conf}), lucide, bare-HSL hazard, and prompt-injection caught`);
