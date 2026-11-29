import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { hashPassword } from "../src/auth.ts";
import { createSchool } from "../src/store/schools.ts";
import { createUser } from "../src/store/users.ts";
import { CATEGORIES, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;

before(async () => {
  app = await startApp();
  const schoolId = createSchool(app.db, "Hillside", CATEGORIES);
  createUser(app.db, { schoolId, email: "teacher@hillside.example", name: "T", role: "teacher", passwordHash: hashPassword("correct horse") });
});

after(() => app.close());

test("signs in with the right password", async () => {
  const response = await app.call("POST", "/api/sessions", { json: { email: "Teacher@Hillside.example", password: "correct horse" } });
  assert.equal(response.status, 201);
  assert.equal(typeof response.body.token, "string");
  const classes = await app.call("GET", "/api/classes", { token: response.body.token });
  assert.equal(classes.status, 200);
});

test("refuses the wrong password", async () => {
  const response = await app.call("POST", "/api/sessions", { json: { email: "teacher@hillside.example", password: "nope" } });
  assert.equal(response.status, 401);
});

test("signing out ends the session", async () => {
  const { body } = await app.call("POST", "/api/sessions", { json: { email: "teacher@hillside.example", password: "correct horse" } });
  assert.equal((await app.call("DELETE", "/api/sessions", { token: body.token })).status, 200);
  assert.equal((await app.call("GET", "/api/classes", { token: body.token })).status, 401);
});
