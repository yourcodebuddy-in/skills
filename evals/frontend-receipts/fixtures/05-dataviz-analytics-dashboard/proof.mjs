#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const [repo, frontendPy] = process.argv.slice(2);
const metrics = JSON.parse(readFileSync(join(repo, "metrics.json"), "utf8"));
if (!metrics.series[0].values.includes(null)) {
  console.error("Expected null gap in Enterprise time series");
  process.exit(1);
}
const q = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "query", "revenue cohort trend comparison", "--surface", "dataviz", "--stateless", "--format", "json"], { encoding: "utf8" });
if (q.status !== 0) {
  console.error(q.stderr || q.stdout);
  process.exit(1);
}
const data = JSON.parse(q.stdout);
if (!data.dataviz || data.dataviz.categoricalCvd8.light.length !== 8 || data.dataviz.categoricalCvd8.dark.length !== 8) {
  console.error("Missing 8-color CVD-safe light+dark pack");
  process.exit(1);
}
console.log(`dataviz CVD-8 light+dark pack verified + null-gap metrics dataset valid`);
