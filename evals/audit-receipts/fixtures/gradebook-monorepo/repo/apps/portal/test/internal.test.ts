import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { FEED_TOKEN, seedClass, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;

beforeEach(async () => {
  app = await startApp();
});

afterEach(() => app.close());

const handIn = async (token: string, assignmentId: number) =>
  (await app.call("POST", `/api/assignments/${assignmentId}/submissions`, { token, json: { text: "work" } })).body.id as number;

test("the feed needs the feed token", async () => {
  assert.equal((await app.call("GET", "/internal/feed")).status, 401);
  assert.equal((await app.call("GET", "/internal/feed", { token: "wrong" })).status, 401);
});

test("the feed lists released grades with guardians", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const id = await handIn(students[0]!.token, quizId);
  await app.call("PUT", `/api/submissions/${id}/grade`, { token: teacher.token, json: { points: 15, release: true } });
  const { body } = await app.call("GET", "/internal/feed", { token: FEED_TOKEN });
  assert.equal(body.items.length, 1);
  assert.equal(body.items[0].studentName, "Hillside Ana Silva");
  assert.equal(body.items[0].score, 15);
  assert.equal(body.items[0].maxPoints, 20);
  assert.deepEqual(body.items[0].guardianEmails, [`guardian.${students[0]!.id}@home.example`]);
});

test("the feed lists only released grades", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const released = await handIn(students[0]!.token, quizId);
  await handIn(students[1]!.token, quizId);
  await app.call("PUT", `/api/submissions/${released}/grade`, { token: teacher.token, json: { points: 15, release: true } });
  const { body } = await app.call("GET", "/internal/feed", { token: FEED_TOKEN });
  assert.deepEqual(
    body.items.map((item: { submissionId: number }) => item.submissionId),
    [released],
  );
});

test("the feed pages with a cursor", async () => {
  const { teacher, students, quizId } = seedClass(app);
  for (const student of students) {
    const id = await handIn(student.token, quizId);
    await app.call("PUT", `/api/submissions/${id}/grade`, { token: teacher.token, json: { points: 10, release: true } });
  }
  const first = await app.call("GET", "/internal/feed?limit=2", { token: FEED_TOKEN });
  assert.equal(first.body.items.length, 2);
  assert.equal(first.body.more, true);
  const rest = await app.call("GET", `/internal/feed?limit=2&cursor=${encodeURIComponent(first.body.cursor)}`, { token: FEED_TOKEN });
  assert.equal(rest.body.items.length, 1);
  assert.equal(rest.body.more, false);
});

test("the export has a school's students, assignments and released points", async () => {
  const { schoolId, teacher, students, quizId } = seedClass(app);
  seedClass(app, "Riverside");
  const id = await handIn(students[0]!.token, quizId);
  await app.call("PUT", `/api/submissions/${id}/grade`, { token: teacher.token, json: { points: 18, release: true } });
  const { body } = await app.call("GET", `/internal/export?school=${schoolId}`, { token: FEED_TOKEN });
  assert.equal(body.students.length, 3);
  assert.equal(body.assignments.length, 1);
  assert.deepEqual(body.submissions, [{ studentNumber: "H-1001", assignmentId: quizId, points: 18 }]);
});
