import type { Db } from "../db.ts";

export type Assignment = {
  id: number;
  classId: number;
  title: string;
  category: string;
  maxPoints: number;
  dueAt: string;
  maxAttempts: number;
};

const SELECT = "SELECT id, class_id AS classId, title, category, max_points AS maxPoints, due_at AS dueAt, max_attempts AS maxAttempts FROM assignments";

export type NewAssignment = Omit<Assignment, "id">;

export const createAssignment = (db: Db, assignment: NewAssignment): number =>
  Number(
    db
      .prepare("INSERT INTO assignments (class_id, title, category, max_points, due_at, max_attempts) VALUES (?, ?, ?, ?, ?, ?)")
      .run(assignment.classId, assignment.title, assignment.category, assignment.maxPoints, assignment.dueAt, assignment.maxAttempts)
      .lastInsertRowid,
  );

export const getAssignment = (db: Db, id: number): Assignment | null =>
  (db.prepare(`${SELECT} WHERE id = ?`).get(id) as Assignment | undefined) ?? null;

export const classAssignments = (db: Db, classId: number): Assignment[] =>
  db.prepare(`${SELECT} WHERE class_id = ? ORDER BY due_at, id`).all(classId) as Assignment[];
