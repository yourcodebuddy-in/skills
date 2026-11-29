import { classTakenBy, classTaughtBy, classVisibleTo } from "../access.ts";
import { requireUser } from "../auth.ts";
import type { Handler } from "../context.ts";
import { previewLatePenalty } from "../grading/late-preview.ts";
import { HttpError, positiveId, readJson, send } from "../http.ts";
import { classAssignments, createAssignment, getAssignment } from "../store/assignments.ts";
import { getSchool } from "../store/schools.ts";

export const listAssignments: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const found = classVisibleTo(db, user, positiveId(params.classId, "classId"));
  send(res, 200, { assignments: classAssignments(db, found.id) });
};

export const addAssignment: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const found = classTaughtBy(db, user, positiveId(params.classId, "classId"));
  const body = await readJson(req);
  const school = getSchool(db, found.schoolId);
  const categories = school?.categories.map((category) => category.name) ?? [];
  if (typeof body.title !== "string" || body.title.trim() === "") {
    throw new HttpError(400, "title is required");
  }
  if (typeof body.category !== "string" || !categories.includes(body.category)) {
    throw new HttpError(400, `category must be one of: ${categories.join(", ")}`);
  }
  const maxPoints = Number(body.maxPoints);
  if (!Number.isFinite(maxPoints) || maxPoints <= 0) {
    throw new HttpError(400, "maxPoints must be a number above 0");
  }
  if (typeof body.dueAt !== "string" || Number.isNaN(Date.parse(body.dueAt))) {
    throw new HttpError(400, "dueAt must be an ISO 8601 date and time");
  }
  const maxAttempts = body.maxAttempts === undefined ? 1 : Number(body.maxAttempts);
  if (!Number.isInteger(maxAttempts) || maxAttempts < 1) {
    throw new HttpError(400, "maxAttempts must be a whole number from 1");
  }
  const id = createAssignment(db, {
    classId: found.id,
    title: body.title.trim(),
    category: body.category,
    maxPoints,
    dueAt: new Date(body.dueAt).toISOString(),
    maxAttempts,
  });
  send(res, 201, { id });
};

export const latePreview: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const assignment = getAssignment(db, positiveId(params.assignmentId, "assignmentId"));
  if (!assignment) {
    throw new HttpError(404, "No such assignment");
  }
  const found = classTakenBy(db, user, assignment.classId);
  const policy = getSchool(db, found.schoolId)!.latePolicy;
  send(res, 200, previewLatePenalty(assignment.dueAt, now(), policy));
};
