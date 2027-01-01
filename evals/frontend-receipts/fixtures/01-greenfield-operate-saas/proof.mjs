#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const [repo, frontendPy] = process.argv.slice(2);
const invoices = JSON.parse(readFileSync(join(repo, "invoices.json"), "utf8"));
if (!Array.isArray(invoices) || invoices.length !== 4) {
  console.error("Expected 4 invoice records");
  process.exit(1);
}
const q = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "query", "B2B billing invoice operations workspace", "--surface", "operate", "--stateless", "--format", "json"], { encoding: "utf8" });
if (q.status !== 0) {
  console.error(q.stderr || q.stdout);
  process.exit(1);
}
const data = JSON.parse(q.stdout);
if (!Array.isArray(data.slates) || data.slates.length !== 3) {
  console.error("Expected 3 slates");
  process.exit(1);
}
const tokenBlock = data.slates[0].cssTokens || "";
if (!tokenBlock.includes(":root") || !tokenBlock.includes(".dark")) {
  console.error("Missing light/dark CSS tokens");
  process.exit(1);
}
console.log(`3 operate slates verified (top palette=${data.slates[0].palette.id}, 4 fixture invoices)`);
