import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { createSession } from "../src/store/sessions.ts";
import { seedClass, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;

beforeEach(async () => {
  app = await startApp();
});

afterEach(() => app.close());

test("a student hands in work", async () => {
  const { students, quizId } = seedClass(app);
  const response = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "Mitochondria" } });
  assert.equal(response.status, 201);
  assert.equal(response.body.attempt, 1);
});

test("refuses an attempt over the limit", async () => {
  const { students, quizId } = seedClass(app);
  const token = students[0]!.token;
  assert.equal((await app.call("POST", `/api/assignments/${quizId}/submissions`, { token, json: { text: "one" } })).status, 201);
  const second = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token, json: { text: "two" } });
  assert.equal(second.status, 409);
});

test("students in another class can't hand in or read work", async () => {
  const { students, quizId } = seedClass(app);
  const other = seedClass(app, "Riverside");
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "mine" } });
  assert.equal((await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: other.students[0]!.token, json: { text: "x" } })).status, 404);
  assert.equal((await app.call("GET", `/api/submissions/${body.id}`, { token: other.students[0]!.token })).status, 404);
  assert.equal((await app.call("GET", `/api/submissions/${body.id}`, { token: other.teacher.token })).status, 404);
});

test("the teacher grades work and the student sees it once released", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "answer" } });
  const draft = await app.call("PUT", `/api/submissions/${body.id}/grade`, { token: teacher.token, json: { points: 17, feedback: "Good" } });
  assert.equal(draft.status, 200);
  assert.equal((await app.call("GET", `/api/submissions/${body.id}`, { token: students[0]!.token })).body.points, null);
  await app.call("PUT", `/api/submissions/${body.id}/grade`, { token: teacher.token, json: { points: 17, feedback: "Good", release: true } });
  const seen = await app.call("GET", `/api/submissions/${body.id}`, { token: students[0]!.token });
  assert.equal(seen.body.points, 17);
  assert.equal(seen.body.feedback, "Good");
});

test("late work loses 10% a day", async () => {
  app.clock.now = new Date("2026-03-11T09:00:00Z");
  const { teacher, students, quizId } = seedClass(app);
  app.clock.now = new Date("2026-03-11T10:00:00Z");
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "late" } });
  app.clock.now = new Date("2026-03-11T16:00:00Z");
  const graded = await app.call("PUT", `/api/submissions/${body.id}/grade`, { token: teacher.token, json: { points: 20, release: true } });
  assert.equal(graded.body.latePenalty, 10);
  assert.equal(graded.body.points, 18);
});

test("work handed in on time keeps its points when graded later", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "on time" } });
  app.clock.now = new Date("2026-03-14T09:00:00Z");
  const token = createSession(app.db, teacher.id, app.clock.now);
  const graded = await app.call("PUT", `/api/submissions/${body.id}/grade`, { token, json: { points: 20, release: true } });
  assert.equal(graded.body.latePenalty, 0);
  assert.equal(graded.body.points, 20);
});

test("a student can't read a classmate's submission", async () => {
  const { students, quizId } = seedClass(app);
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "mine" } });
  assert.equal((await app.call("GET", `/api/submissions/${body.id}`, { token: students[0]!.token })).status, 200);
  assert.equal((await app.call("GET", `/api/submissions/${body.id}`, { token: students[1]!.token })).status, 404);
});

test("attachments are stored and downloaded", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const contentBase64 = Buffer.from("lab notes").toString("base64");
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, {
    token: students[0]!.token,
    json: { text: "see attached", attachment: { name: "notes.txt", contentBase64 } },
  });
  const seen = await app.call("GET", `/api/submissions/${body.id}`, { token: students[0]!.token });
  assert.equal(seen.body.attachmentName, "notes.txt");
  for (const token of [students[0]!.token, teacher.token]) {
    const response = await fetch(`${app.base}/api/submissions/${body.id}/attachment`, { headers: { authorization: `Bearer ${token}` } });
    assert.equal(response.status, 200);
    assert.equal(await response.text(), "lab notes");
    assert.equal(response.headers.get("content-disposition"), "attachment; filename*=UTF-8''notes.txt");
  }
});

test("another class can't download an attachment", async () => {
  const { students, quizId } = seedClass(app);
  const other = seedClass(app, "Riverside");
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, {
    token: students[0]!.token,
    json: { text: "x", attachment: { name: "a.txt", contentBase64: "eA==" } },
  });
  for (const token of [other.students[0]!.token, other.teacher.token]) {
    const response = await fetch(`${app.base}/api/submissions/${body.id}/attachment`, { headers: { authorization: `Bearer ${token}` } });
    assert.equal(response.status, 404);
  }
});

test("a submission without an attachment has none to download", async () => {
  const { students, quizId } = seedClass(app);
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "plain" } });
  const response = await app.call("GET", `/api/submissions/${body.id}/attachment`, { token: students[0]!.token });
  assert.equal(response.status, 404);
});

test("points can't be over the maximum", async () => {
  const { teacher, students, quizId } = seedClass(app);
  const { body } = await app.call("POST", `/api/assignments/${quizId}/submissions`, { token: students[0]!.token, json: { text: "a" } });
  const response = await app.call("PUT", `/api/submissions/${body.id}/grade`, { token: teacher.token, json: { points: 21 } });
  assert.equal(response.status, 400);
});
