import { applyLatePenalty, latePenaltyPercent } from "@markbook/scoring";
import { classTakenBy, classTaughtBy } from "../access.ts";
import { requireUser } from "../auth.ts";
import type { Handler } from "../context.ts";
import { HttpError, positiveId, readJson, send } from "../http.ts";
import { getAssignment } from "../store/assignments.ts";
import { isEnrolled } from "../store/classes.ts";
import { getSchool } from "../store/schools.ts";
import { type Attachment, countAttempts, getAttachment, getSubmission, insertSubmission, saveGrade } from "../store/submissions.ts";

const MAX_TEXT_LENGTH = 100_000;
const MAX_ATTACHMENT_BYTES = 1024 * 1024;

const readAttachment = (value: unknown): Attachment | null => {
  if (value === undefined || value === null) {
    return null;
  }
  const { name, contentBase64 } = value as { name?: unknown; contentBase64?: unknown };
  if (typeof name !== "string" || name.trim() === "" || typeof contentBase64 !== "string") {
    throw new HttpError(400, "attachment must be { name, contentBase64 }");
  }
  const content = Buffer.from(contentBase64, "base64");
  if (content.length > MAX_ATTACHMENT_BYTES) {
    throw new HttpError(400, `attachment must be at most ${MAX_ATTACHMENT_BYTES} bytes`);
  }
  return { name: name.trim(), content };
};

export const submit: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const assignment = getAssignment(db, positiveId(params.assignmentId, "assignmentId"));
  if (!assignment) {
    throw new HttpError(404, "No such assignment");
  }
  classTakenBy(db, user, assignment.classId);
  const used = countAttempts(db, assignment.id, user.id);
  if (used >= assignment.maxAttempts) {
    throw new HttpError(409, `You have used all ${assignment.maxAttempts} attempts at this assignment`);
  }
  const body = await readJson(req);
  if (typeof body.text !== "string" || body.text.trim() === "") {
    throw new HttpError(400, "text is required");
  }
  if (body.text.length > MAX_TEXT_LENGTH) {
    throw new HttpError(400, `text must be at most ${MAX_TEXT_LENGTH} characters`);
  }
  const attachment = readAttachment(body.attachment);
  const id = insertSubmission(db, {
    assignmentId: assignment.id,
    studentId: user.id,
    attempt: used + 1,
    body: body.text,
    submittedAt: now().toISOString(),
    attachment,
  });
  send(res, 201, { id, attempt: used + 1 });
};

export const getOne: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const submission = getSubmission(db, positiveId(params.submissionId, "submissionId"));
  if (!submission) {
    throw new HttpError(404, "No such submission");
  }
  if (user.role === "student" && submission.studentId !== user.id) {
    throw new HttpError(404, "No such submission");
  }
  if (user.role !== "student") {
    classTaughtBy(db, user, submission.classId);
  }
  const hideGrade = user.role === "student" && submission.status !== "released";
  send(res, 200, {
    ...submission,
    points: hideGrade ? null : submission.points,
    latePenalty: hideGrade ? null : submission.latePenalty,
    feedback: hideGrade ? null : submission.feedback,
  });
};

export const downloadAttachment: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const submission = getSubmission(db, positiveId(params.submissionId, "submissionId"));
  if (!submission) {
    throw new HttpError(404, "No such submission");
  }
  if (user.role === "student" && !isEnrolled(db, submission.classId, user.id)) {
    throw new HttpError(404, "No such submission");
  }
  if (user.role !== "student") {
    classTaughtBy(db, user, submission.classId);
  }
  const attachment = getAttachment(db, submission.id);
  if (!attachment) {
    throw new HttpError(404, "This submission has no attachment");
  }
  res.writeHead(200, {
    "content-type": "application/octet-stream",
    "content-length": attachment.content.byteLength,
    "content-disposition": `attachment; filename*=UTF-8''${encodeURIComponent(attachment.name)}`,
  });
  res.end(attachment.content);
};

export const grade: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const submission = getSubmission(db, positiveId(params.submissionId, "submissionId"));
  if (!submission) {
    throw new HttpError(404, "No such submission");
  }
  const found = classTaughtBy(db, user, submission.classId);
  const assignment = getAssignment(db, submission.assignmentId)!;
  const body = await readJson(req);
  const points = Number(body.points);
  if (!Number.isFinite(points) || points < 0 || points > assignment.maxPoints) {
    throw new HttpError(400, `points must be a number from 0 to ${assignment.maxPoints}`);
  }
  const feedback = typeof body.feedback === "string" ? body.feedback : null;
  const gradedAt = now().toISOString();
  const policy = getSchool(db, found.schoolId)!.latePolicy;
  const penalty = latePenaltyPercent(assignment.dueAt, submission.submittedAt, policy);
  const awarded = applyLatePenalty(points, penalty);
  saveGrade(db, submission.id, {
    points: awarded,
    latePenalty: penalty,
    feedback,
    status: body.release === true ? "released" : "draft",
    gradedAt,
  });
  send(res, 200, { id: submission.id, points: awarded, latePenalty: penalty, released: body.release === true });
};
