#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const [repo, frontendPy] = process.argv.slice(2);
const telemetry = JSON.parse(readFileSync(join(repo, "telemetry.json"), "utf8"));
const ap = telemetry.regions.find((r) => r.id === "ap-south");
if (!ap || ap.p95LatencyMs[3] !== null) {
  console.error("Expected null latency sample at 03:00 for ap-south");
  process.exit(1);
}
const q = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "query", "cloud worker queue latency telemetry console", "--surface", "dataviz", "--stateless", "--format", "json"], { encoding: "utf8" });
if (q.status !== 0) {
  console.error(q.stderr || q.stdout);
  process.exit(1);
}
const data = JSON.parse(q.stdout);
if (!data.dataviz || data.dataviz.categoricalCvd8.light.length !== 8 || data.dataviz.categoricalCvd8.dark.length !== 8) {
  console.error("Missing 8-color CVD-safe light+dark pack");
  process.exit(1);
}
console.log(`holdout telemetry dataset verified (ap-south 03:00=null) + CVD-8 light+dark pack ok`);
