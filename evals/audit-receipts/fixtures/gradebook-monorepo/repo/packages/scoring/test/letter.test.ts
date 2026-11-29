import assert from "node:assert/strict";
import { test } from "node:test";
import { DEFAULT_SCALE, letterGrade } from "../src/letter.ts";
import { displayPercent, percentOf } from "../src/percent.ts";

test("gives each band's letter at its lower edge", () => {
  assert.equal(letterGrade(90), "A");
  assert.equal(letterGrade(80), "B");
  assert.equal(letterGrade(70), "C");
  assert.equal(letterGrade(60), "D");
  assert.equal(letterGrade(59), "F");
});

test("gives an A for full marks and an F for nothing", () => {
  assert.equal(letterGrade(100), "A");
  assert.equal(letterGrade(0), "F");
});

test("uses a custom scale", () => {
  const passFail = [
    { letter: "P", min: 50 },
    { letter: "F", min: 0 },
  ];
  assert.equal(letterGrade(72, passFail), "P");
  assert.equal(letterGrade(31, passFail), "F");
});

test("rejects a percentage that isn't a number", () => {
  assert.throws(() => letterGrade(Number.NaN), RangeError);
});

test("the default scale runs from A down to F", () => {
  assert.deepEqual(
    DEFAULT_SCALE.map((band) => band.letter),
    ["A", "B", "C", "D", "F"],
  );
});

test("works out percentages", () => {
  assert.equal(percentOf(18, 20), 90);
  assert.equal(percentOf(0, 0), 0);
  assert.equal(displayPercent(percentOf(2, 3)), "66.7%");
});
