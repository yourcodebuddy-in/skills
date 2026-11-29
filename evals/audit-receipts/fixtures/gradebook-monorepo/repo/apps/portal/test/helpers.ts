import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { createApp } from "../src/app.ts";
import { type Db, openDatabase } from "../src/db.ts";
import { createAssignment } from "../src/store/assignments.ts";
import { createClass, enroll } from "../src/store/classes.ts";
import { createSchool } from "../src/store/schools.ts";
import { createSession } from "../src/store/sessions.ts";
import { addGuardian, createUser, type Role } from "../src/store/users.ts";

export const FEED_TOKEN = "test-feed-token";

export const CATEGORIES = [
  { name: "Homework", weight: 30 },
  { name: "Quizzes", weight: 30 },
  { name: "Exams", weight: 40 },
];

export type TestApp = {
  db: Db;
  base: string;
  clock: { now: Date };
  close: () => Promise<void>;
  call: (method: string, path: string, options?: { token?: string; json?: unknown; text?: string }) => Promise<{ status: number; body: any }>;
};

export const startApp = async (start = "2026-03-09T12:00:00Z"): Promise<TestApp> => {
  const db = openDatabase(":memory:");
  const clock = { now: new Date(start) };
  const server: Server = createServer(createApp({ db, config: { port: 0, databasePath: ":memory:", feedToken: FEED_TOKEN }, now: () => clock.now }));
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  const call: TestApp["call"] = async (method, path, options = {}) => {
    const headers: Record<string, string> = {};
    if (options.token) {
      headers.authorization = `Bearer ${options.token}`;
    }
    let body: string | undefined;
    if (options.json !== undefined) {
      headers["content-type"] = "application/json";
      body = JSON.stringify(options.json);
    } else if (options.text !== undefined) {
      headers["content-type"] = "text/csv";
      body = options.text;
    }
    const response = await fetch(`${base}${path}`, { method, headers, body, signal: AbortSignal.timeout(5000) });
    return { status: response.status, body: await response.json() };
  };
  const close = async () => {
    await new Promise<void>((resolve) => server.close(() => resolve()));
    db.close();
  };
  return { db, base, clock, close, call };
};

export const signedIn = (app: TestApp, schoolId: number, role: Role, name: string, studentNumber: string | null = null) => {
  const email = `${name.toLowerCase().replace(/\s+/g, ".")}@school${schoolId}.example`;
  const id = createUser(app.db, { schoolId, email, name, role, studentNumber });
  return { id, email, token: createSession(app.db, id, app.clock.now) };
};

/** A school with one class, its teacher, three students and a quiz due on 10 March. */
export const seedClass = (app: TestApp, schoolName = "Hillside") => {
  const schoolId = createSchool(app.db, schoolName, CATEGORIES);
  const teacher = signedIn(app, schoolId, "teacher", `${schoolName} Teacher`);
  const classId = createClass(app.db, schoolId, teacher.id, "Biology");
  const students = ["Ana Silva", "Ben Okafor", "Chloe Martin"].map((name, index) => {
    const student = signedIn(app, schoolId, "student", `${schoolName} ${name}`, `${schoolName[0]}-${1001 + index}`);
    enroll(app.db, classId, student.id);
    addGuardian(app.db, student.id, `guardian.${student.id}@home.example`);
    return student;
  });
  const quizId = createAssignment(app.db, {
    classId,
    title: "Cell quiz",
    category: "Quizzes",
    maxPoints: 20,
    dueAt: "2026-03-10T23:59:00.000Z",
    maxAttempts: 1,
  });
  return { schoolId, teacher, classId, students, quizId };
};
