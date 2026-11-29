import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";

import { migrate } from "../src/schema.ts";

test("migrate creates the tables and can run again", () => {
  const db = new DatabaseSync(":memory:");
  migrate(db);
  migrate(db);
  const tables = db
    .prepare("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
    .all()
    .map((row) => row.name);
  assert.deepEqual(tables, [
    "branches",
    "fines",
    "holds",
    "items",
    "libraries",
    "loans",
    "members",
    "outbox",
    "sessions",
    "staff",
    "titles",
  ]);
});
