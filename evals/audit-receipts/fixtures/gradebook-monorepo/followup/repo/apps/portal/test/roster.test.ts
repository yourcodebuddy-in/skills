import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { seedClass, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;

beforeEach(async () => {
  app = await startApp();
});

afterEach(() => app.close());

const ROSTER = [
  "Email,Name,Student Number,Guardian Email",
  "dana.lee@hillside.example,Dana Lee,H-2001,kim.lee@home.example",
  '"ravi@hillside.example","Patel, Ravi",H-2002,',
  "",
].join("\r\n");

test("enrols a roster and creates accounts", async () => {
  const { teacher, classId } = seedClass(app);
  const response = await app.call("POST", `/api/classes/${classId}/roster`, { token: teacher.token, text: ROSTER });
  assert.equal(response.status, 200);
  assert.deepEqual(response.body, { enrolled: 2, newAccounts: 2 });
  const roster = await app.call("GET", `/api/classes/${classId}/roster`, { token: teacher.token });
  assert.equal(roster.body.total, 5);
  assert.ok(roster.body.students.some((student: { name: string }) => student.name === "Patel, Ravi"));
});

test("uploading the same roster twice adds no accounts", async () => {
  const { teacher, classId } = seedClass(app);
  await app.call("POST", `/api/classes/${classId}/roster`, { token: teacher.token, text: ROSTER });
  const again = await app.call("POST", `/api/classes/${classId}/roster`, { token: teacher.token, text: ROSTER });
  assert.deepEqual(again.body, { enrolled: 2, newAccounts: 0 });
});

test("refuses a roster with a bad row", async () => {
  const { teacher, classId } = seedClass(app);
  const response = await app.call("POST", `/api/classes/${classId}/roster`, { token: teacher.token, text: "email,name,student_number\nnope,X,1\n" });
  assert.equal(response.status, 400);
  assert.equal(response.body.error, `The roster file can't be read: row 2: "nope" is not an email address`);
});

test("won't enrol a teacher's account", async () => {
  const { teacher, classId } = seedClass(app);
  const text = `email,name,student_number\n${teacher.email},Someone,9\n`;
  const response = await app.call("POST", `/api/classes/${classId}/roster`, { token: teacher.token, text });
  assert.equal(response.status, 409);
  assert.equal((await app.call("GET", `/api/classes/${classId}/roster`, { token: teacher.token })).body.total, 3);
});
