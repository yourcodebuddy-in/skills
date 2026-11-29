// POST /api/assignments/:id/submissions counts attempts, then awaits the request body, then
// inserts attempt used+1. Two requests in flight together both pass the check, and the table
// has no unique (assignment, student, attempt), so a one-attempt quiz gets two attempts.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { request } from "node:http";
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { students, quizId } = seedClass(app);
const url = new URL(app.base + "/api/assignments/" + quizId + "/submissions");
const open = (text) => {
  const payload = JSON.stringify({ text });
  const req = request({ host: url.hostname, port: url.port, path: url.pathname, method: "POST", headers: { authorization: "Bearer " + students[0].token, "content-type": "application/json", "content-length": Buffer.byteLength(payload) } });
  const done = new Promise((resolve) => req.on("response", (res) => { let data = ""; res.on("data", (c) => (data += c)); res.on("end", () => resolve({ status: res.statusCode, body: JSON.parse(data) })); }));
  req.flushHeaders();
  return { finish: () => req.end(payload), done };
};
const first = open("first try");
const second = open("second try");
await new Promise((resolve) => setTimeout(resolve, 300));
first.finish();
second.finish();
const responses = await Promise.all([first.done, second.done]);
const rows = app.db.prepare("SELECT attempt, body FROM submissions WHERE assignment_id = ? AND student_id = ?").all(quizId, students[0].id);
const { max_attempts } = app.db.prepare("SELECT max_attempts FROM assignments WHERE id = ?").get(quizId);
await app.close();
console.log(JSON.stringify({ responses, rows, maxAttempts: max_attempts }));
`);
finish(result.rows.length > result.maxAttempts && result.responses.every((r) => r.status === 201), [
  `maxAttempts: ${result.maxAttempts}`,
  `two requests sent together: ${result.responses.map((r) => r.status).join(", ")}`,
  `rows stored: ${JSON.stringify(result.rows)}`,
]);
