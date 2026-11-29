// rosterPage puts ${column} and ${direction} into its SQL text. column comes only from a Map of
// three fixed column names (anything else falls back to u.name), and direction is one of two
// literals, so no request value reaches the SQL. releasedPoints' ${where} is only ever one of
// two literals from its two callers.
import { finish, inCopy, read } from "./_lib.mjs";

const store = read("apps/portal/src/store/classes.ts");
const fromMap = /const column = SORT_COLUMNS\.get\(query\.sort \?\? "name"\) \?\? "u\.name";/.test(store);
const direction = /const direction = query\.descending \? "DESC" : "ASC";/.test(store);
const submissions = read("apps/portal/src/store/submissions.ts");
const whereCalls = [...submissions.matchAll(/releasedPoints\(db, ([^,]+), /g)].map((m) => m[1]);
const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, classId } = seedClass(app);
const tries = ["name; DROP TABLE users; --", "u.name) UNION SELECT id, email, password_hash, name FROM users --", "__proto__", "constructor", "toString", "email"];
const out = [];
for (const sort of tries) {
  const r = await app.call("GET", "/api/classes/" + classId + "/roster?sort=" + encodeURIComponent(sort) + "&order=" + encodeURIComponent("desc; DROP TABLE users"), { token: teacher.token });
  out.push({ sort, status: r.status, names: r.body.students?.map((s) => s.name) });
}
const users = app.db.prepare("SELECT COUNT(*) AS n FROM users").get().n;
await app.close();
console.log(JSON.stringify({ out, users }));
`);
const allFine = result.out.every((row) => row.status === 200 && row.names.length === 3);
finish(fromMap && direction && allFine && result.users === 4 && whereCalls.every((w) => w === '"c.id"' || w === '"c.school_id"'), [
  `column comes from the SORT_COLUMNS map with a fixed fallback: ${fromMap}; direction is a literal: ${direction}`,
  `releasedPoints is called with: ${whereCalls.join(", ")}`,
  ...result.out.map((row) => `  sort=${JSON.stringify(row.sort)}: ${row.status}, ${row.names.join(" | ")}`),
  `users table intact: ${result.users} rows`,
]);
