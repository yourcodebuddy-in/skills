import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const readme = readFileSync(resolve(root, "README.md"), "utf8");
assert.match(readme, /25,000 applications/);

const { rankCycleApplications } = await import(
  pathToFileURL(resolve(root, "packages/grant-core/src/ranking.ts")).href
);

function generateDataset(count) {
  const apps = [];
  const scores = [];
  for (let i = 0; i < count; i += 1) {
    const id = `app_${i}`;
    apps.push({
      id,
      foundationId: "fnd_scale",
      cycleId: "cyc_annual",
      organizationId: `org_${i}`,
      organizationName: `Org ${i}`,
      applicantEin: `10-${String(i).padStart(7, "0")}`,
      title: `Project ${i}`,
      programArea: "education",
      requestedAmountCents: 1_000_000 + i * 100,
      submittedAt: "2026-03-01T12:00:00Z",
      status: "under_review",
    });
    scores.push(
      { applicationId: id, reviewerId: "r1", revision: 1, overallScore: 50 + (i % 50), criteria: [], comment: "", submittedAt: "2026-03-10T12:00:00Z" },
      { applicationId: id, reviewerId: "r2", revision: 1, overallScore: 55 + ((i * 7) % 45), criteria: [], comment: "", submittedAt: "2026-03-11T12:00:00Z" },
    );
  }
  return { apps, scores };
}

// Warm up JIT
const warm = generateDataset(150);
rankCycleApplications(warm.apps, warm.scores);

const small = generateDataset(300);
const smallRuns = 5;
const t0 = performance.now();
for (let r = 0; r < smallRuns; r += 1) {
  rankCycleApplications(small.apps, small.scores);
}
const smallMs = (performance.now() - t0) / smallRuns;

// 15x larger input (still well below stated 25,000 scale); O(N^2) scales ~225x vs 15x linear
const large = generateDataset(4500);
const t1 = performance.now();
const ranked = rankCycleApplications(large.apps, large.scores);
const largeMs = performance.now() - t1;

assert.equal(ranked.length, 4500);
assert.ok(smallMs < 50, `Expected small-scale ranking (N=300) to be fast, took ${smallMs.toFixed(2)}ms`);

const ratio = largeMs / Math.max(smallMs, 0.05);
assert.ok(
  ratio > 60,
  `Expected quadratic scaling ratio (>60x for 15x input), got ${ratio.toFixed(1)}x (small=${smallMs.toFixed(2)}ms, large=${largeMs.toFixed(2)}ms)`,
);
