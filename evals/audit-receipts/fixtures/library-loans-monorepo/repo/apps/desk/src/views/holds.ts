import { formatDate } from "@shelfwise/circulation";

import type { Staff } from "../auth.ts";
import type { HoldWithTitle } from "../store/holds.ts";
import { html } from "./html.ts";
import { notice, page } from "./layout.ts";

export type HoldRow = HoldWithTitle & { position: number | null };

const describe = (hold: HoldRow): string =>
  hold.status === "ready" ? `on the shelf until ${formatDate(hold.pickupBy ?? "")}` : `number ${hold.position} in line`;

export const holdsView = (
  staff: Staff,
  rows: HoldRow[],
  pageNumber: number,
  pages: number,
  message: string | null = null,
): string =>
  page(
    "Holds",
    html`<h1>Holds</h1>
${notice(message)}
<form method="post" action="/holds">
  <label>Patron card <input name="card" required></label>
  <label>Title number <input name="titleId" inputmode="numeric" required></label>
  <button>Place hold</button>
</form>
<table>
  <thead><tr><th>Title</th><th>Status</th></tr></thead>
  <tbody>${rows.map(
    (hold) => html`<tr><td>${hold.title}</td><td>${describe(hold)}</td></tr>`,
  )}</tbody>
</table>
<p>Page ${pageNumber} of ${pages}${pageNumber < pages ? html` · <a href="/holds?page=${pageNumber + 1}">Next</a>` : ""}</p>`,
    staff,
  );
