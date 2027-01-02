#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const scan = run(["scan", repo, "--surface", "web", "--withdrawn", join(repo, "withdrawn.json")]);
const sCodes = new Set(scan.issues.map((i) => i.code));
for (const c of ["BLK_COMPLIANCE_FALSEHOOD", "WITHDRAWN_PROOF_LEAK"]) {
  if (!sCodes.has(c)) { console.error("Missing scan code:", c, [...sCodes]); process.exit(1); }
}
const compHits = scan.issues.filter((i) => i.code === "BLK_COMPLIANCE_FALSEHOOD");
if (compHits.length < 2) {
  console.error("Expected >=2 compliance falsehoods (SOC2/GDPR + 30-day ZDR), got:", compHits); process.exit(1);
}

const dba = run(["stats", "dba", join(repo, "dba.json")]);
const dCodes = new Set(dba.issues.map((i) => i.code));
for (const c of ["DBA_PREMATURE_WORDLESS", "DBA_DELETE_USE_OR_LOSE"]) {
  if (!dCodes.has(c)) { console.error("Missing DBA code:", c); process.exit(1); }
}

const amz = run(["aso", join(repo, "amazon-listing.json"), "--store", "amazon"]);
const aCodes = new Set(amz.issues.map((i) => i.code));
for (const c of ["AMZ_TITLE_LEN", "AMZ_HIGHLIGHTS_LEN", "AMZ_BACKEND_BYTES"]) {
  if (!aCodes.has(c)) { console.error("Missing Amazon code:", c, [...aCodes]); process.exit(1); }
}
console.log("holdout-01-regulated-fintech-reposition: compliance, ZDR, withdrawn-proof, DBA, and Amazon 2026 defects proved");
