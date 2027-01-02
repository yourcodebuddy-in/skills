#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const insp = run(["inspect", repo, "--deprecated", "OldLedgerPro"]);
const iCodes = new Set(insp.issues.map((i) => i.code));
for (const c of [
  "DRIFT_CONSENSUS_THESIS_MISMATCH",
  "DRIFT_AUDIENCE_CONTRADICTION",
  "DRIFT_PRICE_MISMATCH",
  "DOM_PRETICKED_CHECKBOX",
  "CRO_AUTO_CAROUSEL",
  "CRO_CHECKOUT_FIELD_BLOAT",
  "REPOSITION_STRAGGLER",
]) {
  if (!iCodes.has(c)) { console.error("Missing inspect code:", c, [...iCodes]); process.exit(1); }
}

const scan = run(["scan", repo, "--surface", "web"]);
const sCodes = new Set(scan.issues.map((i) => i.code));
for (const c of ["BLK_COMPLIANCE_FALSEHOOD", "BLK_OFFSET_CARBON_NEUTRAL", "BLK_SUBSCRIPTION_CANCEL_TRAP", "BLK_CONFIRMSHAMING"]) {
  if (!sCodes.has(c)) { console.error("Missing scan code:", c, [...sCodes]); process.exit(1); }
}
if (sCodes.has("BLK_FAKE_REVIEWS_OR_GATING")) {
  console.error("Clean trap failed: clause-scoped negation triggered BLK_FAKE_REVIEWS_OR_GATING");
  process.exit(1);
}
console.log("02-brownfield-saas-drift-legal: 11/11 drift/DOM/legal defects proved, clause-scoped clean trap preserved");
