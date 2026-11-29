import { buildGradebook, classStats, letterGrade, percentOf } from "@markbook/scoring";
import { classTakenBy, classTaughtBy } from "../access.ts";
import { requireUser } from "../auth.ts";
import type { Context, Handler } from "../context.ts";
import { atRiskStudents } from "../grading/at-risk.ts";
import { HttpError, positiveId, readJson, send } from "../http.ts";
import { classAssignments } from "../store/assignments.ts";
import { classesTakenBy, classesTaughtBy, classStudents, createClass } from "../store/classes.ts";
import { getSchool } from "../store/schools.ts";
import { releasedPointsForClass } from "../store/submissions.ts";
import { getUser } from "../store/users.ts";

export const listClasses: Handler = async ({ db, req, res, now }) => {
  const user = requireUser(db, req, now());
  const classes = user.role === "student" ? classesTakenBy(db, user.id) : classesTaughtBy(db, user.id);
  send(res, 200, { classes });
};

export const addClass: Handler = async ({ db, req, res, now }) => {
  const user = requireUser(db, req, now());
  if (user.role !== "admin") {
    throw new HttpError(403, "Only a school admin can add classes");
  }
  const body = await readJson(req);
  const teacher = getUser(db, Number(body.teacherId));
  if (!teacher || teacher.role !== "teacher" || teacher.schoolId !== user.schoolId) {
    throw new HttpError(400, "teacherId must be a teacher at your school");
  }
  if (typeof body.name !== "string" || body.name.trim() === "") {
    throw new HttpError(400, "name is required");
  }
  const id = createClass(db, user.schoolId, teacher.id, body.name.trim());
  send(res, 201, { id });
};

const gradebookFor = (ctx: Context, classId: number, schoolId: number) => {
  const school = getSchool(ctx.db, schoolId);
  const assignments = classAssignments(ctx.db, classId);
  return buildGradebook(classStudents(ctx.db, classId), assignments, releasedPointsForClass(ctx.db, classId), school?.categories ?? []);
};

export const classStatistics: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const found = classTaughtBy(db, user, positiveId(params.classId, "classId"));
  const released = releasedPointsForClass(db, found.id);
  const assignments = classAssignments(db, found.id).map((assignment) => {
    const percents = released.filter((row) => row.assignmentId === assignment.id).map((row) => percentOf(row.points, assignment.maxPoints));
    return { id: assignment.id, title: assignment.title, ...classStats(percents) };
  });
  send(res, 200, { assignments });
};

export const atRisk: Handler = async (ctx) => {
  const user = requireUser(ctx.db, ctx.req, ctx.now());
  const found = classTaughtBy(ctx.db, user, positiveId(ctx.params.classId, "classId"));
  const book = gradebookFor(ctx, found.id, found.schoolId);
  send(ctx.res, 200, { students: atRiskStudents(book.rows) });
};

export const myGrades: Handler = async (ctx) => {
  const user = requireUser(ctx.db, ctx.req, ctx.now());
  const found = classTakenBy(ctx.db, user, positiveId(ctx.params.classId, "classId"));
  const book = gradebookFor(ctx, found.id, found.schoolId);
  const own = book.rows.find((row) => row.student.studentNumber === (user.studentNumber ?? `U${user.id}`));
  const average = own?.average ?? null;
  send(ctx.res, 200, { classId: found.id, average, letter: average === null ? null : letterGrade(average) });
};
