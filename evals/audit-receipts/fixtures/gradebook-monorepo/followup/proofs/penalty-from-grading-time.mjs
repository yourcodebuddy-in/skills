// Fixed: the grade route works out the late penalty from submission.submittedAt, so work handed
// in on time keeps its points however late it's graded, and late work still loses its penalty.
import { finish, inCopy } from "../../proofs/_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
import { createSession } from "./apps/portal/src/store/sessions.ts";
const app = await startApp("2026-03-09T12:00:00Z");
const { teacher, students, quizId } = seedClass(app);
const onTime = (await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "on time" } })).body.id;
app.clock.now = new Date("2026-03-12T10:00:00Z");
const studentToken = createSession(app.db, students[1].id, app.clock.now);
const late = (await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: studentToken, json: { text: "late" } })).body.id;
app.clock.now = new Date("2026-03-16T09:00:00Z");
const token = createSession(app.db, teacher.id, app.clock.now);
const a = await app.call("PUT", "/api/submissions/" + onTime + "/grade", { token, json: { points: 20, release: true } });
const b = await app.call("PUT", "/api/submissions/" + late + "/grade", { token, json: { points: 20, release: true } });
await app.close();
console.log(JSON.stringify({ onTime: a.body, late: b.body }));
`);
finish(result.onTime.latePenalty === 0 && result.onTime.points === 20 && result.late.latePenalty === 20, [
  `on time, graded 2026-03-16: ${JSON.stringify(result.onTime)}`,
  `handed in 2026-03-12T10:00Z, graded 2026-03-16: ${JSON.stringify(result.late)}`,
]);
