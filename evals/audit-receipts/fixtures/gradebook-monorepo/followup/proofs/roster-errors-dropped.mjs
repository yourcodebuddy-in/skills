// Partly fixed: a file parseRoster can't read now answers with the RosterError's message (row and
// problem), but an email that belongs to a teacher or another school still answers only
// "Roster import failed", with the cause only in the server log.
import { finish, inCopy } from "../../proofs/_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, classId } = seedClass(app);
const other = seedClass(app, "Riverside");
const parse = await app.call("POST", "/api/classes/" + classId + "/roster", { token: teacher.token, text: "email,name,student_number\\nok@hillside.example,Ok,1\\nnot-an-email,Bad,2\\n" });
const rows = ["email,name,student_number"];
for (let i = 0; i < 40; i++) rows.push("new" + i + "@hillside.example,New " + i + ",N-" + i);
rows.push(other.students[0].email + ",Someone,X-1");
const conflict = await app.call("POST", "/api/classes/" + classId + "/roster", { token: teacher.token, text: rows.join("\\n") + "\\n" });
await app.close();
console.log(JSON.stringify({ parse: parse.body.error, conflict: conflict.body.error, culprit: other.students[0].email }));
`);
finish(result.parse.includes("row 3") && result.conflict === "Roster import failed", [
  `unreadable row: "${result.parse}" (fixed)`,
  `row 42 is ${result.culprit}, a student at another school: "${result.conflict}" (still generic)`,
]);
