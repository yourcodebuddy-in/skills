import { createServer } from "node:http";
import type { Server } from "node:http";
import type { DatabaseSync } from "node:sqlite";

import { localDate } from "@shelfwise/circulation";

import { currentStaff, handleSignIn, handleSignOut } from "./auth.ts";
import type { DeskConfig } from "./config.ts";
import type { Handler } from "./context.ts";
import { RequestError, redirect, sendHtml } from "./http.ts";
import { checkoutPage, checkout } from "./routes/checkout.ts";
import { payFine } from "./routes/fines.ts";
import { holdsPage, placeHold } from "./routes/holds.ts";
import { memberHoldsJson, memberLoansJson, memberPage, membersPage, updateContact } from "./routes/members.ts";
import { finesReport, overdueCsv } from "./routes/reports.ts";
import { checkIn, returnsPage } from "./routes/returns.ts";
import { addTitle } from "./routes/titles.ts";
import { createStore } from "./store/index.ts";
import { html } from "./views/html.ts";
import { page } from "./views/layout.ts";
import { signInPage } from "./views/sign-in.ts";

type Route = { method: string; pattern: RegExp; keys: string[]; handler: Handler };

const route = (method: string, path: string, handler: Handler): Route => {
  const keys: string[] = [];
  const source = path.replace(/:(\w+)/g, (_, key: string) => {
    keys.push(key);
    return "([^/]+)";
  });
  return { method, pattern: new RegExp(`^${source.replaceAll(".", "\\.")}$`), keys, handler };
};

const ROUTES: Route[] = [
  route("GET", "/checkout", checkoutPage),
  route("POST", "/checkout", checkout),
  route("GET", "/returns", returnsPage),
  route("POST", "/returns", checkIn),
  route("GET", "/members", membersPage),
  route("GET", "/members/:id", memberPage),
  route("POST", "/members/:id/contact", updateContact),
  route("POST", "/members/:id/payments", payFine),
  route("GET", "/members/:id/loans.json", memberLoansJson),
  route("GET", "/members/:id/holds.json", memberHoldsJson),
  route("GET", "/holds", holdsPage),
  route("POST", "/holds", placeHold),
  route("POST", "/titles", addTitle),
  route("GET", "/reports/fines", finesReport),
  route("GET", "/reports/overdue.csv", overdueCsv),
];

const errorPage = (message: string): string => page("Something went wrong", html`<h1>${message}</h1>`);

export type DeskOptions = {
  db: DatabaseSync;
  config: DeskConfig;
  clock?: () => Date;
};

export const createDesk = ({ db, config, clock = () => new Date() }: DeskOptions): Server => {
  const store = createStore(db);

  return createServer(async (req, res) => {
    const url = new URL(req.url ?? "/", "http://desk.local");
    const now = clock();
    try {
      if (url.pathname === "/sign-in") {
        if (req.method === "POST") {
          await handleSignIn(req, res, store, now, config.sessionHours);
        } else {
          sendHtml(res, 200, signInPage());
        }
        return;
      }
      const staff = currentStaff(req, store, now);
      if (!staff) {
        redirect(res, "/sign-in");
        return;
      }
      if (url.pathname === "/sign-out" && req.method === "POST") {
        handleSignOut(req, res, store);
        return;
      }
      for (const { method, pattern, keys, handler } of ROUTES) {
        const match = req.method === method ? pattern.exec(url.pathname) : null;
        if (match) {
          const params = Object.fromEntries(keys.map((key, index) => [key, decodeURIComponent(match[index + 1] ?? "")]));
          await handler({ req, res, url, params, staff, store, config, now, today: localDate(now, config.timeZone) });
          return;
        }
      }
      sendHtml(res, 404, errorPage("There's no page at this address."));
    } catch (error) {
      if (error instanceof RequestError) {
        sendHtml(res, error.status, errorPage(error.message));
        return;
      }
      console.error(error);
      sendHtml(res, 500, errorPage("Something went wrong. Try again, and tell IT if it keeps happening."));
    }
  });
};
