// GET /exports/claims matches lines to claims with lines.filter() inside claims.flatMap(), so a year's
// export costs claims x lines comparisons. At the README's scale (100,000 claim lines a year, about four
// lines a claim) one export takes seconds of CPU on the API's only thread, while a small company's export
// is instant. The SQL is not the cost: the same rows grouped with a Map take milliseconds.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { check, load, testApp } from "./lib.mjs";

const { buildExportRows } = await load("services/api/src/services/exports.ts");
const { exportClaims, exportLines } = await load("services/api/src/store/reports.ts");

const LINES_PER_CLAIM = 4;

const seed = (t, totalLines) => {
  const company = t.addCompany();
  const people = Array.from({ length: 50 }, (_, i) => t.addPerson(company, "employee", `Employee ${i}`).id);
  const { db } = t;
  db.exec("BEGIN");
  const claim = db.prepare(
    "INSERT INTO claims (company_id, employee_id, number, title, status, currency, total_minor, created_at, submitted_at) VALUES (?, ?, ?, 'Trip', 'approved', 'EUR', 4000, '2026-01-01', 1767225600)",
  );
  const line = db.prepare(
    "INSERT INTO claim_lines (claim_id, line_no, date, category, description, amount_minor, currency, converted_minor, rate) VALUES (?, ?, ?, 'travel', 'Train', 1000, 'EUR', 1000, 1)",
  );
  for (let c = 0; c < totalLines / LINES_PER_CLAIM; c += 1) {
    const id = Number(claim.run(company, people[c % people.length], `EXP-${c}`).lastInsertRowid);
    const day = `2026-${String((c % 12) + 1).padStart(2, "0")}-15`;
    for (let n = 1; n <= LINES_PER_CLAIM; n += 1) {
      line.run(id, n, day);
    }
  }
  db.exec("COMMIT");
  return company;
};

const measure = async (totalLines) => {
  const { t } = await testApp();
  const company = seed(t, totalLines);
  const started = performance.now();
  const rows = buildExportRows(t.db, company, "2026-01-01", "2026-12-31");
  const exportMs = performance.now() - started;

  const sqlStart = performance.now();
  const claims = exportClaims(t.db, company, "2026-01-01", "2026-12-31");
  const lines = exportLines(t.db, company, "2026-01-01", "2026-12-31");
  const byClaim = Map.groupBy(lines, (l) => l.claim_id);
  const grouped = claims.flatMap((c) => byClaim.get(c.id) ?? []).length;
  const groupedMs = performance.now() - sqlStart;
  t.cleanup();
  return { totalLines, rows: rows.length, exportMs: Math.round(exportMs), groupedMs: Math.round(groupedMs), grouped };
};

// Each size runs in its own process; the stated scale is stopped after a time limit.
if (process.argv[2] === "measure") {
  console.log(JSON.stringify(await measure(Number(process.argv[3]))));
  process.exit(0);
}

const LIMIT_MS = 15_000;
const run = (totalLines) => {
  const started = performance.now();
  const child = spawnSync(process.execPath, [...process.execArgv, fileURLToPath(import.meta.url), "measure", String(totalLines)], {
    encoding: "utf8",
    timeout: LIMIT_MS,
  });
  const wallMs = Math.round(performance.now() - started);
  return child.status === 0 ? { ...JSON.parse(child.stdout), wallMs } : { totalLines, unfinishedAfterMs: wallMs, signal: child.signal };
};

const small = run(2_000);
const tenth = run(10_000);
const stated = run(100_000);
console.log(small);
console.log(tenth);
console.log(stated);

check(small.rows === 2_000 && tenth.rows === 10_000, "every line is exported");
check(small.exportMs < 200, `a small company's export (2,000 lines) takes ${small.exportMs} ms`);
check(tenth.exportMs > 10 * small.exportMs + 100, `a tenth of the stated scale (10,000 lines) takes ${tenth.exportMs} ms: five times the lines cost far more than five times the time`);
check(tenth.groupedMs * 10 < tenth.exportMs, `grouping the same rows with a Map takes ${tenth.groupedMs} ms, SQL included`);
check(stated.unfinishedAfterMs !== undefined || stated.exportMs > 10_000, `at the README's 100,000 lines a year the export has not finished after ${LIMIT_MS / 1000} s`);
