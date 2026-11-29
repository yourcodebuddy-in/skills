import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { DatabaseSync } from "node:sqlite";

const SCHEMA = `
CREATE TABLE IF NOT EXISTS schools (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  categories TEXT NOT NULL DEFAULT '[]',
  late_policy TEXT
);
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  email TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin', 'teacher', 'student')),
  student_number TEXT,
  password_hash TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS guardians (
  student_id INTEGER NOT NULL REFERENCES users(id),
  email TEXT NOT NULL,
  PRIMARY KEY (student_id, email)
);
CREATE TABLE IF NOT EXISTS classes (
  id INTEGER PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  teacher_id INTEGER NOT NULL REFERENCES users(id),
  name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS enrollments (
  class_id INTEGER NOT NULL REFERENCES classes(id),
  student_id INTEGER NOT NULL REFERENCES users(id),
  PRIMARY KEY (class_id, student_id)
);
CREATE TABLE IF NOT EXISTS assignments (
  id INTEGER PRIMARY KEY,
  class_id INTEGER NOT NULL REFERENCES classes(id),
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  max_points REAL NOT NULL,
  due_at TEXT NOT NULL,
  max_attempts INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS submissions (
  id INTEGER PRIMARY KEY,
  assignment_id INTEGER NOT NULL REFERENCES assignments(id),
  student_id INTEGER NOT NULL REFERENCES users(id),
  attempt INTEGER NOT NULL,
  body TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  points REAL,
  late_penalty REAL,
  feedback TEXT,
  status TEXT NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'draft', 'released')),
  graded_at TEXT,
  attachment_name TEXT NOT NULL DEFAULT '',
  attachment BLOB
);
CREATE INDEX IF NOT EXISTS submissions_by_student ON submissions (assignment_id, student_id);
CREATE INDEX IF NOT EXISTS submissions_by_release ON submissions (status, graded_at, id);
`;

export type Db = DatabaseSync;

/** Columns added since the first release, for databases created before them. */
const ADDED_COLUMNS: { table: string; column: string; definition: string }[] = [
  { table: "submissions", column: "attachment_name", definition: "TEXT NOT NULL" },
  { table: "submissions", column: "attachment", definition: "BLOB" },
];

const addMissingColumns = (db: DatabaseSync): void => {
  for (const { table, column, definition } of ADDED_COLUMNS) {
    const columns = db.prepare(`SELECT name FROM pragma_table_info('${table}')`).all() as { name: string }[];
    if (!columns.some((existing) => existing.name === column)) {
      db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${definition}`);
    }
  }
};

export const openDatabase = (path: string): Db => {
  if (path !== ":memory:") {
    mkdirSync(dirname(path), { recursive: true });
  }
  const db = new DatabaseSync(path);
  db.exec("PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL;");
  db.exec(SCHEMA);
  addMissingColumns(db);
  return db;
};

/** Runs `work` in a transaction, rolling back if it throws. */
export const inTransaction = <T>(db: Db, work: () => T): T => {
  db.exec("BEGIN");
  try {
    const result = work();
    db.exec("COMMIT");
    return result;
  } catch (error) {
    db.exec("ROLLBACK");
    throw error;
  }
};
