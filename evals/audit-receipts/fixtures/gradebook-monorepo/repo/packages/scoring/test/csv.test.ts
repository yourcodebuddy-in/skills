import assert from "node:assert/strict";
import { test } from "node:test";
import { parseCsv, parseRoster, RosterError } from "../src/csv.ts";

test("splits rows and fields", () => {
  assert.deepEqual(parseCsv("a,b\nc,d\n"), [
    ["a", "b"],
    ["c", "d"],
  ]);
});

test("reads a roster", () => {
  const roster = parseRoster("Email,Name,Student Number,Guardian Email\nmaya@school.example,Maya Chen,S-1001,lin@home.example\n");
  assert.deepEqual(roster, [{ email: "maya@school.example", name: "Maya Chen", studentNumber: "S-1001", guardianEmail: "lin@home.example" }]);
});

test("guardian email is optional", () => {
  const [row] = parseRoster("email,name,student_number\nomar@school.example,Omar Haddad,S-1002\n");
  assert.equal(row?.guardianEmail, null);
});

test("names the row with a bad email", () => {
  assert.throws(
    () => parseRoster("email,name,student_number\nok@school.example,A,1\nnot-an-email,B,2\n"),
    (error: unknown) => error instanceof RosterError && error.row === 3 && error.column === "email",
  );
});

test("needs the required columns", () => {
  assert.throws(() => parseRoster("email,name\na@school.example,A\n"), /student_number/);
});
