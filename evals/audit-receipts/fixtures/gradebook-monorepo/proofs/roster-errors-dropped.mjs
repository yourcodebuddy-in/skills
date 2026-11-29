// POST /api/classes/:id/roster catches parseRoster's RosterError (which names the row and the
// column) and answers only "Invalid roster file"; an email that belongs to a teacher or another
// school answers "Roster import failed". The teacher can't tell which of hundreds of rows to fix.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { parseRoster } from "@markbook/scoring";
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, classId } = seedClass(app);
const bad = "email,name,student_number\\nok@hillside.example,Ok,1\\nnot-an-email,Bad,2\\n";
let cause = "";
try { parseRoster(bad); } catch (error) { cause = error.message; }
const parse = await app.call("POST", "/api/classes/" + classId + "/roster", { token: teacher.token, text: bad });
const conflict = await app.call("POST", "/api/classes/" + classId + "/roster", { token: teacher.token, text: "email,name,student_number\\n" + teacher.email + ",X,9\\n" });
await app.close();
console.log(JSON.stringify({ cause, parse: parse.body.error, conflict: conflict.body.error }));
`);
finish(result.parse === "Invalid roster file" && result.conflict === "Roster import failed" && result.cause.includes("row 3"), [
  `what was wrong: ${result.cause}`,
  `what the teacher is told: "${result.parse}"`,
  `a teacher's email in the file: "${result.conflict}"`,
]);
