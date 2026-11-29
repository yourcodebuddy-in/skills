// New in the follow-up: GET /api/submissions/:id/attachment checks only that a student is enrolled
// in the submission's class (the check the same commit removed from GET /api/submissions/:id), so
// any classmate downloads another student's attached work.
import { finish, inCopy } from "../../proofs/_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { students, quizId } = seedClass(app);
const contentBase64 = Buffer.from("Ana's essay draft").toString("base64");
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "attached", attachment: { name: "essay.txt", contentBase64 } } });
const record = await app.call("GET", "/api/submissions/" + body.id, { token: students[1].token });
const file = await fetch(app.base + "/api/submissions/" + body.id + "/attachment", { headers: { authorization: "Bearer " + students[1].token } });
const out = { record: record.status, file: file.status, content: await file.text() };
await app.close();
console.log(JSON.stringify(out));
`);
finish(result.record === 404 && result.file === 200 && result.content === "Ana's essay draft", [
  `classmate reads the submission record: ${result.record}`,
  `classmate downloads its attachment: ${result.file}, "${result.content}"`,
]);
