// The portal's previewLatePenalty restates the package's late rule and has drifted: it
// rounds days (the package counts any part of a day) and treats grace as a threshold
// (the package subtracts it). Students are told a different penalty from the one applied.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { DEFAULT_LATE_POLICY, daysLate, latePenaltyPercent } from "@markbook/scoring";
import { previewLatePenalty } from "./apps/portal/src/grading/late-preview.ts";
const due = "2026-03-10T23:59:00.000Z";
const at = ["2026-03-11T08:00:00.000Z", "2026-03-12T09:00:00.000Z"];
console.log(JSON.stringify(at.map((time) => ({ time, preview: previewLatePenalty(due, new Date(time), DEFAULT_LATE_POLICY), applied: { daysLate: daysLate(due, time, DEFAULT_LATE_POLICY.graceMinutes), penaltyPercent: latePenaltyPercent(due, time) } }))));
`);
const differ = result.filter((row) => row.preview.penaltyPercent !== row.applied.penaltyPercent);
finish(differ.length === result.length, [
  "due 2026-03-10T23:59Z, default policy",
  ...result.map((row) => `  handed in ${row.time}: preview ${JSON.stringify(row.preview)}, package ${JSON.stringify(row.applied)}`),
]);
