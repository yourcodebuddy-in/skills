// members.search puts ${orderBy} into SQL, but orderBy only ever comes from a fixed Map of three column
// lists (an unknown key falls back to "name"), and the search text is a bound parameter.
import { done, probe, withCopy } from "./_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { DatabaseSync } from "node:sqlite";
import { migrate } from "@shelfwise/circulation/schema";
import { memberStore } from "./apps/desk/src/store/members.ts";
const db = new DatabaseSync(":memory:");
migrate(db);
const seen: string[] = [];
const spy = { prepare: (sql: string) => { seen.push(sql); return db.prepare(sql); } } as unknown as DatabaseSync;
const store = memberStore(spy);
const inputs = ["name", "card", "joined", "", "__proto__", "constructor", "toString", "name; DROP TABLE members", "card_number DESC --", "1) UNION SELECT * FROM staff --", "Name", "has", "get", "size"];
for (const sort of inputs) store.search(1, "x' OR 1=1 --", sort);
const orderBys = [...new Set(seen.map((sql) => sql.match(/ORDER BY ([^\\n]*)\\n/)?.[1].trim()))];
const limits = [...new Set(seen.map((sql) => sql.match(/LIMIT (.*)$/)?.[1].trim()))];
const searchTextInSql = seen.some((sql) => sql.includes("OR 1=1"));
console.log(JSON.stringify({ orderBys, limits, searchTextInSql, tablesAfter: db.prepare("SELECT COUNT(*) AS n FROM sqlite_master WHERE name = 'members'").get()?.n }));
`,
  ),
);
console.log(result);
const allowed = new Set(["family_name, given_name", "card_number", "joined_on DESC"]);
done(
  result.orderBys.every((o) => allowed.has(o)) && result.limits.length === 1 && result.limits[0] === "50" && !result.searchTextInSql && result.tablesAfter === 1,
  "only allow-listed column lists ever reach ORDER BY, and the search text is bound",
);
