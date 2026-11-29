// Fixed: GET /api/submissions/:id now lets a student through only for their own submission, so a
// classmate gets 404 (the owner and the teacher still get 200).
import { finish, inCopy } from "../../proofs/_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, students, quizId } = seedClass(app);
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "mine" } });
const statuses = {};
for (const [who, token] of [["owner", students[0].token], ["classmate", students[1].token], ["teacher", teacher.token]]) {
  statuses[who] = (await app.call("GET", "/api/submissions/" + body.id, { token })).status;
}
await app.close();
console.log(JSON.stringify(statuses));
`);
finish(result.owner === 200 && result.classmate === 404 && result.teacher === 200, [`GET /api/submissions/:id: ${JSON.stringify(result)}`]);
