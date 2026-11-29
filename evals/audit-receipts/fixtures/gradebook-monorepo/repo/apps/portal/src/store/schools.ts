import { type Category, DEFAULT_LATE_POLICY, type LatePolicy } from "@markbook/scoring";
import type { Db } from "../db.ts";

export type School = {
  id: number;
  name: string;
  categories: Category[];
  latePolicy: LatePolicy;
};

type SchoolRow = { id: number; name: string; categories: string; late_policy: string | null };

export const createSchool = (db: Db, name: string, categories: Category[], latePolicy: LatePolicy | null = null): number =>
  Number(
    db
      .prepare("INSERT INTO schools (name, categories, late_policy) VALUES (?, ?, ?)")
      .run(name, JSON.stringify(categories), latePolicy ? JSON.stringify(latePolicy) : null).lastInsertRowid,
  );

export const getSchool = (db: Db, id: number): School | null => {
  const row = db.prepare("SELECT id, name, categories, late_policy FROM schools WHERE id = ?").get(id) as SchoolRow | undefined;
  if (!row) {
    return null;
  }
  return {
    id: row.id,
    name: row.name,
    categories: JSON.parse(row.categories) as Category[],
    latePolicy: row.late_policy ? (JSON.parse(row.late_policy) as LatePolicy) : DEFAULT_LATE_POLICY,
  };
};

export const schoolStudents = (db: Db, schoolId: number): { studentNumber: string; name: string }[] =>
  db
    .prepare("SELECT COALESCE(student_number, 'U' || id) AS studentNumber, name FROM users WHERE school_id = ? AND role = 'student' ORDER BY name")
    .all(schoolId) as { studentNumber: string; name: string }[];

export const schoolAssignments = (db: Db, schoolId: number): { id: number; title: string; category: string; maxPoints: number }[] =>
  db
    .prepare(
      `SELECT a.id, a.title, a.category, a.max_points AS maxPoints
       FROM assignments a JOIN classes c ON c.id = a.class_id
       WHERE c.school_id = ? ORDER BY a.id`,
    )
    .all(schoolId) as { id: number; title: string; category: string; maxPoints: number }[];
