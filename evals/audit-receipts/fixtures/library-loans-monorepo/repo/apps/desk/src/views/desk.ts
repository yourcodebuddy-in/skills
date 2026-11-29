import type { Staff } from "../auth.ts";
import { html } from "./html.ts";
import { notice, page } from "./layout.ts";

export type Outcome = { message: string; tone: "ok" | "error" } | null;

export const checkoutView = (staff: Staff, outcome: Outcome): string =>
  page(
    "Check out",
    html`<h1>Check out</h1>
${notice(outcome?.message ?? null, outcome?.tone)}
<form method="post" action="/checkout">
  <label>Patron card <input name="card" inputmode="numeric" autocomplete="off" required autofocus></label>
  <label>Item barcode <input name="barcode" inputmode="numeric" autocomplete="off" required></label>
  <button>Check out</button>
</form>`,
    staff,
  );

export const returnsView = (staff: Staff, outcome: Outcome): string =>
  page(
    "Check in",
    html`<h1>Check in</h1>
${notice(outcome?.message ?? null, outcome?.tone)}
<form method="post" action="/returns">
  <label>Item barcode <input name="barcode" inputmode="numeric" autocomplete="off" required autofocus></label>
  <button>Check in</button>
</form>`,
    staff,
  );
