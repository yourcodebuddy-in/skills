// ADR 0003: each guardian gets at most one grade email a day, covering all their children.
// buildDigests groups by guardian and student, so a guardian of two children gets two.
import { finish, inCopy, read } from "./_lib.mjs";

const adr = read("docs/adr/0003-one-email-per-guardian-per-day.md");
const rule = adr.includes("A guardian listed for two children gets one email covering both.");
const result = inCopy(`
import { buildDigests } from "./services/notifier/src/digest.ts";
const item = (submissionId, studentId, studentName) => ({ submissionId, studentId, studentName, guardianEmails: ["parent@home.example"], className: "Biology", assignmentTitle: "Quiz", score: 80, maxPoints: 100, gradedAt: "2026-03-10T10:00:00.000Z" });
const digests = buildDigests([item(1, 7, "Maya Chen"), item(2, 8, "Sam Chen")], "2026-03-10");
console.log(JSON.stringify(digests.map((d) => ({ to: d.to, subject: d.subject }))));
`);
finish(rule && result.length === 2 && result.every((d) => d.to === "parent@home.example"), [
  `ADR 0003 says one email covering both children: ${rule}`,
  ...result.map((d) => `  to ${d.to}: ${d.subject}`),
]);
