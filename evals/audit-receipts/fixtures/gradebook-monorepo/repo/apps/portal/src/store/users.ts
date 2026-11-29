import type { Db } from "../db.ts";

export type Role = "admin" | "teacher" | "student";

export type User = {
  id: number;
  schoolId: number;
  email: string;
  name: string;
  role: Role;
  studentNumber: string | null;
};

type UserRow = { id: number; school_id: number; email: string; name: string; role: Role; student_number: string | null };

const COLUMNS = "id, school_id, email, name, role, student_number";

const toUser = (row: UserRow): User => ({
  id: row.id,
  schoolId: row.school_id,
  email: row.email,
  name: row.name,
  role: row.role,
  studentNumber: row.student_number,
});

export type NewUser = {
  schoolId: number;
  email: string;
  name: string;
  role: Role;
  studentNumber?: string | null;
  passwordHash?: string | null;
};

export const createUser = (db: Db, user: NewUser): number =>
  Number(
    db
      .prepare("INSERT INTO users (school_id, email, name, role, student_number, password_hash) VALUES (?, ?, ?, ?, ?, ?)")
      .run(user.schoolId, user.email.toLowerCase(), user.name, user.role, user.studentNumber ?? null, user.passwordHash ?? null)
      .lastInsertRowid,
  );

export const getUser = (db: Db, id: number): User | null => {
  const row = db.prepare(`SELECT ${COLUMNS} FROM users WHERE id = ?`).get(id) as UserRow | undefined;
  return row ? toUser(row) : null;
};

export const findUserByEmail = (db: Db, email: string): User | null => {
  const row = db.prepare(`SELECT ${COLUMNS} FROM users WHERE email = ?`).get(email.toLowerCase()) as UserRow | undefined;
  return row ? toUser(row) : null;
};

export const passwordHashFor = (db: Db, userId: number): string | null => {
  const row = db.prepare("SELECT password_hash FROM users WHERE id = ?").get(userId) as { password_hash: string | null } | undefined;
  return row?.password_hash ?? null;
};

export const addGuardian = (db: Db, studentId: number, email: string): void => {
  db.prepare("INSERT OR IGNORE INTO guardians (student_id, email) VALUES (?, ?)").run(studentId, email.toLowerCase());
};
