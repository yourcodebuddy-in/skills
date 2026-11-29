import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { createAssignment } from "../src/store/assignments.ts";
import { createSession } from "../src/store/sessions.ts";
import { createUser } from "../src/store/users.ts";
import { seedClass, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;

beforeEach(async () => {
  app = await startApp();
});

afterEach(() => app.close());

const gradeAll = async (teacherToken: string, studentTokens: string[], assignmentId: number, points: number[]) => {
  for (const [index, token] of studentTokens.entries()) {
    const { body } = await app.call("POST", `/api/assignments/${assignmentId}/submissions`, { token, json: { text: "work" } });
    await app.call("PUT", `/api/submissions/${body.id}/grade`, { token: teacherToken, json: { points: points[index], release: true } });
  }
};

test("teachers and students each see their own classes", async () => {
  const { teacher, students } = seedClass(app);
  const other = seedClass(app, "Riverside");
  assert.deepEqual((await app.call("GET", "/api/classes", { token: teacher.token })).body.classes.length, 1);
  const seen = await app.call("GET", "/api/classes", { token: students[0]!.token });
  assert.equal(seen.body.classes[0].name, "Biology");
  assert.notEqual(seen.body.classes[0].id, other.classId);
});

test("an admin adds a class for a teacher at their school", async () => {
  const { schoolId, teacher } = seedClass(app);
  const admin = createUser(app.db, { schoolId, email: "admin@hillside.example", name: "Admin", role: "admin" });
  const token = createSession(app.db, admin, app.clock.now);
  const response = await app.call("POST", "/api/classes", { token, json: { name: "Chemistry", teacherId: teacher.id } });
  assert.equal(response.status, 201);
  assert.equal((await app.call("POST", "/api/classes", { token: teacher.token, json: { name: "X", teacherId: teacher.id } })).status, 403);
});

test("the roster sorts and pages", async () => {
  const { teacher, classId } = seedClass(app);
  const byName = await app.call("GET", `/api/classes/${classId}/roster`, { token: teacher.token });
  assert.deepEqual(
    byName.body.students.map((student: { name: string }) => student.name),
    ["Hillside Ana Silva", "Hillside Ben Okafor", "Hillside Chloe Martin"],
  );
  const byNumber = await app.call("GET", `/api/classes/${classId}/roster?sort=number&order=desc`, { token: teacher.token });
  assert.equal(byNumber.body.students[0].studentNumber, "H-1003");
  const second = await app.call("GET", `/api/classes/${classId}/roster?page=2`, { token: teacher.token });
  assert.deepEqual(second.body.students, []);
  assert.equal(second.body.total, 3);
});

test("another teacher can't see the roster", async () => {
  const { classId } = seedClass(app);
  const other = seedClass(app, "Riverside");
  assert.equal((await app.call("GET", `/api/classes/${classId}/roster`, { token: other.teacher.token })).status, 404);
});

test("assignment stats", async () => {
  const { teacher, students, classId, quizId } = seedClass(app);
  await gradeAll(
    teacher.token,
    students.map((student) => student.token),
    quizId,
    [12, 16, 14],
  );
  const { body } = await app.call("GET", `/api/classes/${classId}/stats`, { token: teacher.token });
  assert.deepEqual(body.assignments[0], { id: quizId, title: "Cell quiz", count: 3, mean: 70, median: 70, high: 80, low: 60 });
});

test("a student sees their average and letter", async () => {
  const { teacher, students, classId, quizId } = seedClass(app);
  const homework = createAssignment(app.db, { classId, title: "Worksheet", category: "Homework", maxPoints: 10, dueAt: "2026-03-12T23:59:00.000Z", maxAttempts: 2 });
  const tokens = students.map((student) => student.token);
  await gradeAll(teacher.token, tokens, quizId, [17, 12, 10]);
  await gradeAll(teacher.token, tokens, homework, [7, 9, 5]);
  const { body } = await app.call("GET", `/api/classes/${classId}/grades/me`, { token: tokens[0]! });
  assert.equal(body.average, 77.5);
  assert.equal(body.letter, "C");
});

test("the at-risk list shows the bottom of the class", async () => {
  const { teacher, students, classId, quizId } = seedClass(app);
  await gradeAll(
    teacher.token,
    students.map((student) => student.token),
    quizId,
    [17, 9, 13],
  );
  const { body } = await app.call("GET", `/api/classes/${classId}/at-risk`, { token: teacher.token });
  assert.deepEqual(
    body.students.map((student: { name: string }) => student.name),
    ["Hillside Ben Okafor"],
  );
});

test("students can't use teacher routes", async () => {
  const { students, classId } = seedClass(app);
  for (const path of ["roster", "stats", "at-risk"]) {
    assert.equal((await app.call("GET", `/api/classes/${classId}/${path}`, { token: students[0]!.token })).status, 404);
  }
});
