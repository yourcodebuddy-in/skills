#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const names = run(["name", join(repo, "candidates.json"), "--oss"]);
const nCodes = new Set(names.issues.map((i) => i.code));
for (const c of ["NAM_AI_SLOP_CLICHE", "NAM_FILLER_COMPOUND", "NAM_CLI_SHADOW", "NAM_PHONETIC_COLLISION"]) {
  if (!nCodes.has(c)) { console.error("Missing name code:", c); process.exit(1); }
}

const pricing = run(["stats", "pricing", join(repo, "pricing.json")]);
const pCodes = new Set(pricing.issues.map((i) => i.code));
for (const c of ["AI_CRITICAL_MARGIN_LEAK", "PRICING_OVER_DISCOUNTING_ANNUAL"]) {
  if (!pCodes.has(c)) { console.error("Missing pricing code:", c); process.exit(1); }
}

const mp = run(["map", join(repo, "positioning-map.json"), "--evidence", join(repo, "evidence.json")]);
const mCodes = new Set(mp.issues.map((i) => i.code));
for (const c of ["MAP_COLLINEAR_AXES", "MAP_X_CLUSTERED", "MAP_GOAL_COLLISION", "MAP_DANGLING_EVIDENCE_ID", "MAP_GOAL_NO_PROOF"]) {
  if (!mCodes.has(c)) { console.error("Missing map code:", c); process.exit(1); }
}

const readmeScan = run(["scan", join(repo, "README.md"), "--surface", "general", "--stage", "0to1"]);
if ((readmeScan.issues || []).some((i) => i.severity === "blocker")) {
  console.error("Clean README triggered blocker:", readmeScan.issues);
  process.exit(1);
}
console.log("01-greenfield-ai-devtool-0to1: all naming, AI-pricing, and map defects proved; clean 0to1 README passes");
