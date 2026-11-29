import type { Db } from "../db.ts";

export type SubmissionStatus = "submitted" | "draft" | "released";

export type Submission = {
  id: number;
  assignmentId: number;
  classId: number;
  studentId: number;
  attempt: number;
  body: string;
  submittedAt: string;
  points: number | null;
  latePenalty: number | null;
  feedback: string | null;
  status: SubmissionStatus;
  gradedAt: string | null;
};

export const getSubmission = (db: Db, id: number): Submission | null =>
  (db
    .prepare(
      `SELECT s.id, s.assignment_id AS assignmentId, a.class_id AS classId, s.student_id AS studentId, s.attempt, s.body,
              s.submitted_at AS submittedAt, s.points, s.late_penalty AS latePenalty, s.feedback, s.status, s.graded_at AS gradedAt
       FROM submissions s JOIN assignments a ON a.id = s.assignment_id
       WHERE s.id = ?`,
    )
    .get(id) as Submission | undefined) ?? null;

export const countAttempts = (db: Db, assignmentId: number, studentId: number): number =>
  (db.prepare("SELECT COUNT(*) AS n FROM submissions WHERE assignment_id = ? AND student_id = ?").get(assignmentId, studentId) as { n: number }).n;

export type NewSubmission = { assignmentId: number; studentId: number; attempt: number; body: string; submittedAt: string };

export const insertSubmission = (db: Db, submission: NewSubmission): number =>
  Number(
    db
      .prepare("INSERT INTO submissions (assignment_id, student_id, attempt, body, submitted_at) VALUES (?, ?, ?, ?, ?)")
      .run(submission.assignmentId, submission.studentId, submission.attempt, submission.body, submission.submittedAt).lastInsertRowid,
  );

export type Grade = { points: number; latePenalty: number; feedback: string | null; status: "draft" | "released"; gradedAt: string };

export const saveGrade = (db: Db, id: number, grade: Grade): void => {
  db.prepare("UPDATE submissions SET points = ?, late_penalty = ?, feedback = ?, status = ?, graded_at = ? WHERE id = ?").run(
    grade.points,
    grade.latePenalty,
    grade.feedback,
    grade.status,
    grade.gradedAt,
    id,
  );
};

export type ReleasedPoints = { studentNumber: string; assignmentId: number; points: number };

/** The points of each student's latest released attempt at each assignment, for classes matching `where`. */
const releasedPoints = (db: Db, where: string, id: number): ReleasedPoints[] =>
  db
    .prepare(
      `SELECT COALESCE(u.student_number, 'U' || u.id) AS studentNumber, s.assignment_id AS assignmentId, s.points
       FROM submissions s
       JOIN assignments a ON a.id = s.assignment_id
       JOIN classes c ON c.id = a.class_id
       JOIN users u ON u.id = s.student_id
       WHERE ${where} = ? AND s.status = 'released'
         AND s.attempt = (SELECT MAX(attempt) FROM submissions l
                          WHERE l.assignment_id = s.assignment_id AND l.student_id = s.student_id AND l.status = 'released')`,
    )
    .all(id) as ReleasedPoints[];

export const releasedPointsForClass = (db: Db, classId: number): ReleasedPoints[] => releasedPoints(db, "c.id", classId);

export const releasedPointsForSchool = (db: Db, schoolId: number): ReleasedPoints[] => releasedPoints(db, "c.school_id", schoolId);
