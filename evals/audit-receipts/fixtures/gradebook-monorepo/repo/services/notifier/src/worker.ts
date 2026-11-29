import type { FeedItem } from "@markbook/scoring";
import { alertsFor } from "./alerts.ts";
import { buildDigests } from "./digest.ts";
import type { Message } from "./mailer.ts";
import type { FeedPage } from "./portal-client.ts";
import type { State } from "./state.ts";

export type DigestDeps = {
  state: State;
  passMark: number;
  fetchFeed: (cursor: string) => Promise<FeedPage>;
  send: (message: Message) => Promise<void>;
  now: () => Date;
};

/**
 * Reads every grade released since the last run, sends the day's digests and any
 * pass-mark alerts, and moves the cursor on once they have all gone.
 */
export const runDigest = async (deps: DigestDeps, date: string): Promise<{ grades: number; sent: number }> => {
  const items: FeedItem[] = [];
  let cursor = deps.state.cursor();
  for (;;) {
    const page = await deps.fetchFeed(cursor);
    items.push(...page.items);
    cursor = page.cursor;
    if (!page.more) {
      break;
    }
  }
  const messages = [...buildDigests(items, date), ...alertsFor(items, deps.passMark)];
  let sent = 0;
  for (const message of messages) {
    if (deps.state.wasSent(message.key)) {
      continue;
    }
    await deps.send(message);
    deps.state.markSent(message.key, deps.now());
    sent += 1;
  }
  deps.state.setCursor(cursor);
  return { grades: items.length, sent };
};
