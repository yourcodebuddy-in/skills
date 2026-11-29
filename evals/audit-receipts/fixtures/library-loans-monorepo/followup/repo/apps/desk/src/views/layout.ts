import type { Staff } from "../auth.ts";
import { html } from "./html.ts";
import type { Html } from "./html.ts";

const NAV = [
  ["/checkout", "Check out"],
  ["/returns", "Check in"],
  ["/members", "Patrons"],
  ["/holds", "Holds"],
  ["/reports/fines", "Fines report"],
  ["/reports/overdue.csv", "Overdue list"],
] as const;

export const page = (title: string, body: Html, staff: Staff | null = null): string =>
  `<!doctype html>${
    html`<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${title} · Shelfwise Desk</title>
  <link rel="stylesheet" href="/desk.css">
</head>
<body>
  <header>
    <strong>Shelfwise Desk</strong>
    ${
      staff
        ? html`<nav>${NAV.map(([href, label]) => html`<a href="${href}">${label}</a>`)}</nav>
    <form method="post" action="/sign-out"><span>${staff.name}</span> <button>Sign out</button></form>`
        : ""
    }
  </header>
  <main>${body}</main>
</body>
</html>`.html
  }`;

export const notice = (message: string | null, tone: "ok" | "error" = "ok"): Html =>
  message ? html`<p class="notice ${tone}" role="status">${message}</p>` : html``;
