import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = process.cwd();
const doc = readFileSync(resolve(root, "docs/REVIEWING.md"), "utf8");
assert.match(doc, /GRANT_RELEASE_OK\.txt/);
assert.match(doc, /10\/10/);
assert.equal(existsSync(resolve(root, "GRANT_RELEASE_OK.txt")), false);
