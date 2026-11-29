import type { Db } from "../db.ts";

export type SchoolClass = {
  id: number;
  schoolId: number;
  teacherId: number;
  name: string;
};

type ClassRow = { id: number; school_id: number; teacher_id: number; name: string };

const toClass = (row: ClassRow): SchoolClass => ({ id: row.id, schoolId: row.school_id, teacherId: row.teacher_id, name: row.name });

export const createClass = (db: Db, schoolId: number, teacherId: number, name: string): number =>
  Number(db.prepare("INSERT INTO classes (school_id, teacher_id, name) VALUES (?, ?, ?)").run(schoolId, teacherId, name).lastInsertRowid);

export const getClass = (db: Db, id: number): SchoolClass | null => {
  const row = db.prepare("SELECT id, school_id, teacher_id, name FROM classes WHERE id = ?").get(id) as ClassRow | undefined;
  return row ? toClass(row) : null;
};

export const classesTaughtBy = (db: Db, teacherId: number): SchoolClass[] =>
  (db.prepare("SELECT id, school_id, teacher_id, name FROM classes WHERE teacher_id = ? ORDER BY name").all(teacherId) as ClassRow[]).map(toClass);

export const classesTakenBy = (db: Db, studentId: number): SchoolClass[] =>
  (
    db
      .prepare(
        "SELECT c.id, c.school_id, c.teacher_id, c.name FROM classes c JOIN enrollments e ON e.class_id = c.id WHERE e.student_id = ? ORDER BY c.name",
      )
      .all(studentId) as ClassRow[]
  ).map(toClass);

export const isEnrolled = (db: Db, classId: number, studentId: number): boolean =>
  db.prepare("SELECT 1 FROM enrollments WHERE class_id = ? AND student_id = ?").get(classId, studentId) !== undefined;

export const enroll = (db: Db, classId: number, studentId: number): void => {
  db.prepare("INSERT OR IGNORE INTO enrollments (class_id, student_id) VALUES (?, ?)").run(classId, studentId);
};

export type RosterEntry = { id: number; name: string; email: string; studentNumber: string | null };

const SORT_COLUMNS = new Map([
  ["name", "u.name"],
  ["number", "u.student_number"],
  ["email", "u.email"],
]);

export type RosterQuery = { sort: string | null; descending: boolean; page: number; pageSize: number };

/** One page of a class roster. `page` starts at 1. */
export const rosterPage = (db: Db, classId: number, query: RosterQuery): { students: RosterEntry[]; total: number } => {
  const column = SORT_COLUMNS.get(query.sort ?? "name") ?? "u.name";
  const direction = query.descending ? "DESC" : "ASC";
  const students = db
    .prepare(
      `SELECT u.id, u.name, u.email, u.student_number AS studentNumber
       FROM enrollments e JOIN users u ON u.id = e.student_id
       WHERE e.class_id = ?
       ORDER BY ${column} ${direction}, u.id
       LIMIT ? OFFSET ?`,
    )
    .all(classId, query.pageSize, (query.page - 1) * query.pageSize) as RosterEntry[];
  const { total } = db.prepare("SELECT COUNT(*) AS total FROM enrollments WHERE class_id = ?").get(classId) as { total: number };
  return { students, total };
};

export type ClassStudent = { id: number; name: string; studentNumber: string };

export const classStudents = (db: Db, classId: number): ClassStudent[] =>
  db
    .prepare(
      `SELECT u.id, u.name, COALESCE(u.student_number, 'U' || u.id) AS studentNumber
       FROM enrollments e JOIN users u ON u.id = e.student_id WHERE e.class_id = ? ORDER BY u.name`,
    )
    .all(classId) as ClassStudent[];
