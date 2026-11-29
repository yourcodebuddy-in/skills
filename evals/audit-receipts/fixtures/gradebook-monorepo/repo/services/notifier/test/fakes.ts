import type { FeedItem } from "@markbook/scoring";
import type { Message } from "../src/mailer.ts";
import type { FeedPage } from "../src/portal-client.ts";

let nextId = 1;

export const feedItem = (overrides: Partial<FeedItem> = {}): FeedItem => {
  const id = nextId++;
  return {
    submissionId: id,
    studentId: 7,
    studentName: "Maya Chen",
    guardianEmails: ["lin.chen@home.example"],
    className: "Biology",
    assignmentTitle: `Quiz ${id}`,
    score: 84,
    maxPoints: 100,
    gradedAt: `2026-03-10T1${id % 10}:00:00.000Z`,
    ...overrides,
  };
};

/** A feed that serves `items` in pages of `pageSize`, using the index as the cursor. */
export const fakeFeed = (items: FeedItem[], pageSize = 2) => {
  const calls: string[] = [];
  const fetchFeed = async (cursor: string): Promise<FeedPage> => {
    calls.push(cursor);
    const start = cursor === "" ? 0 : Number(cursor);
    const page = items.slice(start, start + pageSize);
    return { items: page, cursor: String(start + page.length), more: page.length === pageSize };
  };
  return { fetchFeed, calls };
};

export const fakeMailbox = () => {
  const sent: Message[] = [];
  let failOn: string | null = null;
  return {
    sent,
    failFor: (to: string | null) => {
      failOn = to;
    },
    send: async (message: Message) => {
      if (message.to === failOn) {
        throw new Error("mail API unavailable");
      }
      sent.push(message);
    },
  };
};
