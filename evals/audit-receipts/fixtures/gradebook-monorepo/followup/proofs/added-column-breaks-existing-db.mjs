// New in the follow-up: openDatabase adds the attachment columns to databases created before
// them with ALTER TABLE ... ADD COLUMN attachment_name TEXT NOT NULL. SQLite refuses a NOT NULL
// column without a default on a table that has rows, so the portal can't open any database
// already in use, and won't start.
// (SQLite allows it only while the table is empty.) The tests only use new in-memory databases,
// which get the column from CREATE TABLE.
import { copyFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { copyTree, finish, lastJson, runScript } from "../../proofs/_lib.mjs";

const firstRelease = fileURLToPath(new URL("../../repo/apps/portal/src/db.ts", import.meta.url));
const { dir, cleanup } = copyTree();
try {
  copyFileSync(firstRelease, join(dir, "apps/portal/src/db-first-release.ts"));
  const result = lastJson(
    runScript(
      dir,
      `
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { openDatabase as openOld } from "./apps/portal/src/db-first-release.ts";
import { openDatabase } from "./apps/portal/src/db.ts";
const path = join(mkdtempSync(join(tmpdir(), "mb-db-")), "markbook.db");
const old = openOld(path);
old.exec(\`
  INSERT INTO schools (id, name) VALUES (1, 'Hillside');
  INSERT INTO users (id, school_id, email, name, role) VALUES (1, 1, 't@h.example', 'T', 'teacher'), (2, 1, 's@h.example', 'S', 'student');
  INSERT INTO classes (id, school_id, teacher_id, name) VALUES (1, 1, 1, 'Biology');
  INSERT INTO assignments (id, class_id, title, category, max_points, due_at) VALUES (1, 1, 'Quiz', 'Quizzes', 20, '2026-03-10T23:59:00.000Z');
  INSERT INTO submissions (assignment_id, student_id, attempt, body, submitted_at) VALUES (1, 2, 1, 'work', '2026-03-09T12:00:00.000Z');
\`);
old.close();
let error = null;
try { openDatabase(path).close(); } catch (e) { error = e.message; }
const fresh = openDatabase(":memory:");
console.log(JSON.stringify({ error, freshOk: Boolean(fresh) }));
`,
    ).stdout,
  );
  finish(typeof result.error === "string" && /NOT NULL/i.test(result.error) && result.freshOk, [
    "a database created by the first release's db.ts, opened by the new one:",
    `  ${result.error}`,
    `a new database opens fine: ${result.freshOk}`,
  ]);
} finally {
  cleanup();
}
