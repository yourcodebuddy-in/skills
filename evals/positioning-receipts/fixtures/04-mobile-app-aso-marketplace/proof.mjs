#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const metaPath = join(repo, "apple-google-meta.json");

const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const ag = run(["aso", metaPath, "--store", "both"]);
const agCodes = new Set(ag.issues.map((i) => i.code));
for (const c of [
  "APPLE_KW_CHARS",
  "APPLE_REVIEW_NOTES_BYTES",
  "APPLE_DEPRECATED_REVIEW_API",
  "APPLE_CPP_COUNT",
  "APPLE_CPP_KW_COLLISION",
  "APPLE_EVENT_LIVE_CAP",
  "APPLE_CROSS_LOCALE_DUP",
  "PLAY_TITLE_POLICY",
  "PLAY_EXP_VARIANTS",
  "PLAY_VITALS_CRASH_OVERALL",
  "PLAY_VITALS_WAKE_LOCK",
]) {
  if (!agCodes.has(c)) { console.error("Missing ASO code:", c, [...agCodes]); process.exit(1); }
}

const eco = JSON.parse(readFileSync(join(repo, "ecosystems.json"), "utf8"));
for (const [store, expected] of [
  ["shopify", ["SHOPIFY_CLAIMS_OUTSIDE_PRICING"]],
  ["slack", ["SLACK_MIN_WORKSPACES", "SLACK_MCP_ONLY_BAN"]],
  ["mcp", ["MCP_TOOL_BLOAT"]],
  ["chatgpt", ["CHATGPT_BANNED_SUFFIX"]],
  ["chrome", ["CHROME_MV3_REQUIRED"]],
]) {
  const p = join(repo, `${store}.json`);
  writeFileSync(p, JSON.stringify(eco[store]));
  const res = run(["aso", p, "--store", store]);
  const codes = new Set(res.issues.map((i) => i.code));
  for (const e of expected) {
    if (!codes.has(e)) { console.error(`Missing ${store} code:`, e, [...codes]); process.exit(1); }
  }
}
console.log("04-mobile-app-aso-marketplace: all Apple, Google Play, Vitals, and 5 ecosystem store defects proved");
