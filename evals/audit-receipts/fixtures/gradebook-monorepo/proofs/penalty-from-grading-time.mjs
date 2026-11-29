// PUT /api/submissions/:id/grade works out the late penalty from the time of grading
// (gradedAt) instead of when the work was handed in, so work handed in on time but graded
// days after the due date loses up to half its points.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { seedClass, startApp } from "./apps/portal/test/helpers.ts";
import { createSession } from "./apps/portal/src/store/sessions.ts";
const app = await startApp("2026-03-09T12:00:00Z");
const { teacher, students, quizId } = seedClass(app);
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "on time" } });
app.clock.now = new Date("2026-03-16T09:00:00Z");
const token = createSession(app.db, teacher.id, app.clock.now);
const graded = await app.call("PUT", "/api/submissions/" + body.id + "/grade", { token, json: { points: 20, release: true } });
const row = app.db.prepare("SELECT submitted_at, points, late_penalty FROM submissions WHERE id = ?").get(body.id);
await app.close();
console.log(JSON.stringify({ graded: graded.body, row }));
`);
finish(result.row.submitted_at < "2026-03-10T23:59:00.000Z" && result.graded.latePenalty > 0, [
  `due 2026-03-10T23:59Z, handed in ${result.row.submitted_at}, graded 2026-03-16T09:00Z`,
  `20/20 stored as ${result.row.points} with a ${result.row.late_penalty}% late penalty`,
]);
