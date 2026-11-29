// The portal's feed puts points in FeedItem.score (docs/api.md: "the points awarded"); the
// notifier's alerts and the package's formatGradeLine read score as a percentage. Together,
// 18 out of 20 (90%) emails guardians "18% (F)" and a below-the-pass-mark alert.
import { finish, inCopy } from "./_lib.mjs";

const result = inCopy(`
import { FEED_TOKEN, seedClass, startApp } from "./apps/portal/test/helpers.ts";
import { alertsFor } from "./services/notifier/src/alerts.ts";
import { buildDigests } from "./services/notifier/src/digest.ts";
const app = await startApp();
const { teacher, students, quizId } = seedClass(app);
const { body } = await app.call("POST", "/api/assignments/" + quizId + "/submissions", { token: students[0].token, json: { text: "work" } });
await app.call("PUT", "/api/submissions/" + body.id + "/grade", { token: teacher.token, json: { points: 18, release: true } });
const feed = await app.call("GET", "/internal/feed", { token: FEED_TOKEN });
await app.close();
const alerts = alertsFor(feed.body.items, 60);
const digests = buildDigests(feed.body.items, "2026-03-09");
console.log(JSON.stringify({ item: feed.body.items[0], alerts, digest: digests[0]?.text }));
`);
const ok = result.item.score === 18 && result.item.maxPoints === 20 && result.alerts.length === 1 && result.digest.includes("18% (F)");
finish(ok, [
  `feed item from the portal: score ${result.item.score}, maxPoints ${result.item.maxPoints} (90%)`,
  `notifier alert: ${result.alerts[0]?.subject} / ${result.alerts[0]?.text.split("\n")[0]}`,
  `digest line: ${result.digest?.split("\n")[2]}`,
]);
