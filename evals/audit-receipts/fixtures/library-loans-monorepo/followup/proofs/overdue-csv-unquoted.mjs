// New: the overdue CSV joins fields with commas and never quotes them, so a title with a comma (or a
// quote) splits into extra columns and every later column of that row lands under the wrong heading.
// apps/desk/src/csv.ts already has a quoting toCsv that the new report doesn't use.
import { done, probe, withCopy } from "../../proofs/_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { startDesk } from "./apps/desk/test/helpers.ts";
const desk = await startDesk();
desk.db.exec(\`
  INSERT INTO titles (id, library_id, name, material) VALUES (9, 1, 'Sapiens, A Brief History of Humankind', 'book');
  INSERT INTO items (id, library_id, branch_id, title_id, barcode) VALUES (9, 1, 1, 9, '31000000000094');
  INSERT INTO loans (library_id, branch_id, item_id, member_id, checked_out_on, due_on) VALUES (1, 1, 9, 1, '2026-02-10', '2026-03-03');
\`);
const response = await desk.request("/reports/overdue.csv", { cookie: await desk.signIn("S100") });
await desk.close();
console.log(JSON.stringify({ lines: response.text.split("\\r\\n") }));
`,
  ),
);
const [header, row] = result.lines;
const columns = (line) => line.split(",");
const byHeading = Object.fromEntries(columns(header).map((name, i) => [name, columns(row)[i]]));
console.log({ header, row, byHeading });
done(columns(row).length === columns(header).length + 1 && byHeading.barcode === " A Brief History of Humankind", "a comma in a title shifts the row's columns");
