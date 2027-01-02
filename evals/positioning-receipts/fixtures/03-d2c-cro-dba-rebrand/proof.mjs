#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const dba = run(["stats", "dba", join(repo, "dba-survey.json")]);
const dCodes = new Set(dba.issues.map((i) => i.code));
for (const c of ["DBA_PREMATURE_WORDLESS", "DBA_DELETE_USE_OR_LOSE"]) {
  if (!dCodes.has(c)) { console.error("Missing DBA code:", c); process.exit(1); }
}

const vis = run(["dba-vis", join(repo, "dba-visuals.json")]);
const vCodes = new Set(vis.issues.map((i) => i.code));
for (const c of ["VIS_COLOR_DRIFT", "VIS_COLOR_COLLISION", "VIS_WCAG_CONTRAST", "VIS_PBCM_LOW"]) {
  if (!vCodes.has(c)) { console.error("Missing VIS code:", c); process.exit(1); }
}

const ma = run(["stats", "ma", join(repo, "ma-portfolio.json")]);
const mCodes = new Set(ma.issues.map((i) => i.code));
for (const c of ["PORTFOLIO_BELOW_BREAKEVEN", "MA_OVER_ACTIVATION"]) {
  if (!mCodes.has(c)) { console.error("Missing MA code:", c); process.exit(1); }
}
if (ma.ma.route !== "FIX_PHYSICAL_AVAILABILITY_OR_PRICING") {
  console.error("Unexpected MA route:", ma.ma.route); process.exit(1);
}

const ab = run(["stats", "abcheck", "--baseline", "0.02", "--mde", "0.20", "--weekly-visitors", "2100", "--control-n", "440", "--variant-n", "560"]);
if (ab.decision !== "NO_TEST_QUALITATIVE" || ab.srm.status !== "HARD_FAIL_INVALID_TEST") {
  console.error("Unexpected AB gate/SRM:", ab.decision, ab.srm); process.exit(1);
}
console.log("03-d2c-cro-dba-rebrand: all DBA, visual, MA/portfolio, low-traffic, and SRM defects proved");
