import type { DatabaseSync } from "node:sqlite";

import type { NoticeKind, NoticePayload } from "@shelfwise/circulation";

export const outboxStore = (db: DatabaseSync) => ({
  enqueue: (libraryId: number, memberId: number, kind: NoticeKind, payload: NoticePayload, now: Date): void => {
    db.prepare("INSERT INTO outbox (library_id, member_id, kind, payload, created_at) VALUES (?, ?, ?, ?, ?)").run(
      libraryId,
      memberId,
      kind,
      JSON.stringify(payload),
      now.toISOString(),
    );
  },
});
