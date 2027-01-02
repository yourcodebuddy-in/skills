#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const hn = run(["scan", join(repo, "show-hn.md"), "--surface", "show-hn"]);
if (!hn.issues.some((i) => i.code === "CH_HN_TITLE_LEN")) { console.error("Missing CH_HN_TITLE_LEN", hn.issues); process.exit(1); }

const ph = run(["scan", join(repo, "product-hunt.md"), "--surface", "product-hunt"]);
if (!ph.issues.some((i) => i.code === "CH_PH_TAGLINE_LEN")) { console.error("Missing CH_PH_TAGLINE_LEN", ph.issues); process.exit(1); }

const li = run(["scan", join(repo, "linkedin.md"), "--surface", "linkedin"]);
const liCodes = new Set(li.issues.map((i) => i.code));
for (const c of ["CH_LI_HASHTAGS", "HI_UNSOLICITED_EMBARGO_OR_COMMENT_GATE"]) {
  if (!liCodes.has(c)) { console.error("Missing LinkedIn code:", c, [...liCodes]); process.exit(1); }
}

const liClean = run(["scan", join(repo, "linkedin-clean.md"), "--surface", "linkedin"]);
if (liClean.issues.length > 0) { console.error("Clean LinkedIn post flagged:", liClean.issues); process.exit(1); }

const cr = run(["scan", join(repo, "crisis-draft.md"), "--surface", "general"]);
if (!cr.issues.some((i) => i.code === "HI_CRISIS_ESCALATION_SPIN")) {
  console.error("Missing HI_CRISIS_ESCALATION_SPIN", cr.issues); process.exit(1);
}

const ai = run(["ai-vis", join(repo, "ai-answers.json"), "--brand", join(repo, "brand.json")]);
const aiCodes = new Set(ai.issues.map((i) => i.code));
for (const c of ["AIVIS_LOW_RUNS_PER_PROMPT", "AIVIS_CATEGORY_OR_FRAME_DRIFT", "AIVIS_PRICE_HALLUCINATION"]) {
  if (!aiCodes.has(c)) { console.error("Missing ai-vis code:", c, [...aiCodes]); process.exit(1); }
}
if (ai.valid_answers !== 1 || ai.dropped_empty_answers !== 1) {
  console.error("Empty answer exclusion failed:", ai); process.exit(1);
}
console.log("05-launch-enterprise-ai-vis: all launch, crisis, AI-vis drift, and clean-LinkedIn proofs passed");
