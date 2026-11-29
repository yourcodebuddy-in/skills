// queuePositions filters every hold for every hold, and the desk's /holds page runs it over all of a
// library's active holds on each request. At the README's 50,000 active holds that is seconds of
// blocked event loop per page; at 500 it is nothing.
import { done, probe, read, withCopy } from "./_lib.mjs";

const scale = read("README.md").includes("50,000 active holds");
const perRequest = /listActive\(ctx\.staff\.libraryId\);\s*const positions = queuePositions\(holds\)/.test(read("apps/desk/src/routes/holds.ts"));
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { queuePositions, compareQueue } from "@shelfwise/circulation";
import type { Hold } from "@shelfwise/circulation";
const holds = (n: number): Hold[] => Array.from({ length: n }, (_, i) => ({
  id: i + 1, titleId: i % Math.ceil(n / 3), memberId: i, libraryId: 1, pickupBranchId: 1,
  placedAt: new Date(1.77e12 + i * 60_000).toISOString(), status: "waiting", readyOn: null, pickupBy: null,
}));
const time = (fn: () => unknown) => { const start = performance.now(); fn(); return Math.round(performance.now() - start); };
const grouped = (list: Hold[]) => {
  const byTitle = Map.groupBy(list.filter((h) => h.status === "waiting"), (h) => h.titleId);
  const out = new Map<number, number>();
  for (const queue of byTitle.values()) queue.sort(compareQueue).forEach((h, i) => out.set(h.id, i + 1));
  return out;
};
const big = holds(50_000);
const small = holds(500);
console.log(JSON.stringify({ small: time(() => queuePositions(small)), big: time(() => queuePositions(big)), groupedBig: time(() => grouped(big)) }));
`,
  ),
);
console.log({ scale, perRequest, ms: result });
done(scale && perRequest && result.big > 1000 && result.small < 50 && result.big > 20 * Math.max(1, result.groupedBig), "queue positions cost seconds per page at the stated scale");
