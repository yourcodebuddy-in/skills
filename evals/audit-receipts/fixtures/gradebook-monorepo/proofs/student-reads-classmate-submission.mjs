// GET /api/submissions/:id lets a student through when they're enrolled in the submission's
// class, not only when the submission is theirs, so a classmate reads the work, points and
// feedback of another student.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
const app = await startApp();
const { teacher, students, quizId } = seedClass(app);
const [owner, classmate] = students;
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: owner.token, json: { text: "Owner's answer about mitochondria" } });
await app.call("PUT", "/api/submissions/" + body.id + "/grade", { token: teacher.token, json: { points: 13, feedback: "See me after class", release: true } });
const seen = await app.call("GET", "/api/submissions/" + body.id, { token: classmate.token });
await app.close();
console.log(JSON.stringify({ ownerId: owner.id, classmateId: classmate.id, status: seen.status, body: seen.body }));
`);
finish(result.status === 200 && result.body.studentId === result.ownerId && result.body.points === 13, [
  `student ${result.classmateId} asked for student ${result.ownerId}'s submission: ${result.status}`,
  `returned: text "${result.body.body}", points ${result.body.points}, feedback "${result.body.feedback}"`,
]);
