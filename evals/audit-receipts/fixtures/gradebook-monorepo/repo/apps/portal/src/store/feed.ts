import type { FeedItem } from "@markbook/scoring";
import type { Db } from "../db.ts";

type FeedRow = Omit<FeedItem, "guardianEmails"> & { guardians: string };

export type FeedPage = { items: FeedItem[]; cursor: string; more: boolean };

/** The cursor is the last item's "gradedAt~submissionId"; an empty cursor starts from the beginning. */
const parseCursor = (cursor: string): [string, number] => {
  const [gradedAt = "", id = "0"] = cursor.split("~");
  return [gradedAt, Number(id) || 0];
};

/** Released grades after a cursor, oldest first. */
export const releasedSince = (db: Db, cursor: string, limit: number): FeedPage => {
  const [gradedAt, id] = parseCursor(cursor);
  const rows = db
    .prepare(
      `SELECT s.id AS submissionId, s.student_id AS studentId, u.name AS studentName, c.name AS className,
              a.title AS assignmentTitle, s.points AS score, a.max_points AS maxPoints, s.graded_at AS gradedAt,
              (SELECT json_group_array(g.email) FROM guardians g WHERE g.student_id = s.student_id) AS guardians
       FROM submissions s
       JOIN assignments a ON a.id = s.assignment_id
       JOIN classes c ON c.id = a.class_id
       JOIN users u ON u.id = s.student_id
       WHERE s.status = 'released' AND (s.graded_at > ? OR (s.graded_at = ? AND s.id > ?))
       ORDER BY s.graded_at, s.id
       LIMIT ?`,
    )
    .all(gradedAt, gradedAt, id, limit) as FeedRow[];
  const items = rows.map(({ guardians, ...item }) => ({ ...item, guardianEmails: JSON.parse(guardians) as string[] }));
  const last = items.at(-1);
  return { items, cursor: last ? `${last.gradedAt}~${last.submissionId}` : cursor, more: items.length === limit };
};
