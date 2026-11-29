import type { Db } from "./db.ts";
import { HttpError } from "./http.ts";
import { getClass, isEnrolled, type SchoolClass } from "./store/classes.ts";
import type { User } from "./store/users.ts";

/** The class, if the user teaches it. Classes the user can't see are 404, not 403. */
export const classTaughtBy = (db: Db, user: User, classId: number): SchoolClass => {
  const found = getClass(db, classId);
  if (!found || user.role !== "teacher" || found.teacherId !== user.id) {
    throw new HttpError(404, "No such class");
  }
  return found;
};

/** The class, if the user is a student enrolled in it. */
export const classTakenBy = (db: Db, user: User, classId: number): SchoolClass => {
  const found = getClass(db, classId);
  if (!found || user.role !== "student" || !isEnrolled(db, classId, user.id)) {
    throw new HttpError(404, "No such class");
  }
  return found;
};

/** The class, if the user teaches it or is enrolled in it. */
export const classVisibleTo = (db: Db, user: User, classId: number): SchoolClass =>
  user.role === "teacher" ? classTaughtBy(db, user, classId) : classTakenBy(db, user, classId);
