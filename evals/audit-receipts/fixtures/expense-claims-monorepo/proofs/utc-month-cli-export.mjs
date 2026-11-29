// `outlay export` without --month exports "the current month" (apps/cli/README.md), taken as
// io.now().toISOString().slice(0, 7): the UTC month, not the user's. In California on the evening of
// 31 March it downloads April (empty so far); in Berlin just after midnight on 1 May, April again.
import { check, cliIo, load } from "./lib.mjs";

const { main } = await load("apps/cli/src/main.ts");
const now = new Date("2026-04-01T03:30:00Z");
const requested = [];
const fetch = async (input) => {
  requested.push(new URL(String(input)).search);
  return new Response("claim\n", { status: 200, headers: { "content-type": "text/csv" } });
};
const { io } = cliIo(fetch, { now });
await main(["export"], io);
const local = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Los_Angeles" }).format(now);
console.log("local date in Los Angeles:", local, "| CLI requested:", requested);
check(local === "2026-03-31" && requested[0]?.includes("from=2026-04-01&to=2026-04-30"), "on 31 March in California the CLI exports April");
