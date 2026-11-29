import { readFileSync } from "node:fs";
import { isValidDay, startOfWeek, weekDays } from "@quarterhour/timecalc";
import { requireMember } from "../auth.ts";
import { amountForMinutes, formatDayLabel, formatHours, formatMoney } from "../format.ts";
import { html, page, raw } from "../html.ts";
import { HttpError, positiveInt, sendHtml } from "../http.ts";
import type { Context, Router } from "../router.ts";
import { listWeek, type WeekEntry } from "../store/entries.ts";
import { timesheetStatus, type TimesheetStatus } from "../store/timesheets.ts";

const STYLESHEET = readFileSync(new URL("../../public/site.css", import.meta.url), "utf8");

const STATUS_LABELS: Record<TimesheetStatus, string> = {
  open: "Open",
  submitted: "Submitted, waiting for approval",
  approved: "Approved",
};

interface ProjectTotal {
  name: string;
  minutes: number;
  billableMinutes: number;
  hourlyRateCents: number;
}

const projectTotals = (entries: WeekEntry[]): ProjectTotal[] => {
  const totals = new Map<number, ProjectTotal>();
  for (const entry of entries) {
    const total = totals.get(entry.projectId) ?? {
      name: entry.projectName,
      minutes: 0,
      billableMinutes: 0,
      hourlyRateCents: entry.hourlyRateCents,
    };
    total.minutes += entry.minutes;
    total.billableMinutes += entry.billable ? entry.minutes : 0;
    totals.set(entry.projectId, total);
  }
  return [...totals.values()].sort((a, b) => a.name.localeCompare(b.name));
};

const weekPage = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const week = ctx.params.week ?? "";
  if (!isValidDay(week) || startOfWeek(week) !== week) {
    throw new HttpError(400, "week must be the Monday that starts the week, in YYYY-MM-DD form");
  }
  const entries = listWeek(ctx.db, workspaceId, member.userId, week);
  const status = timesheetStatus(ctx.db, workspaceId, member.userId, week);

  const rows = entries
    .map(
      (entry) => html`<tr>
        <td>${formatDayLabel(entry.date)}</td>
        <td>${entry.projectName}</td>
        <td>${entry.description}</td>
        <td class="num">${formatHours(entry.minutes)}</td>
        <td>${entry.billable ? "Billable" : "Not billable"}</td>
      </tr>`,
    )
    .join("");

  const days = weekDays(week).map((day) => {
    const minutes = entries.filter((entry) => entry.date === day).reduce((sum, entry) => sum + entry.minutes, 0);
    return html`<li><span>${formatDayLabel(day)}</span> <span class="num">${formatHours(minutes)}</span></li>`;
  });

  const totals = projectTotals(entries).map(
    (total) => html`<tr>
      <td>${total.name}</td>
      <td class="num">${formatHours(total.minutes)}</td>
      <td class="num">${formatMoney(amountForMinutes(total.billableMinutes, total.hourlyRateCents))}</td>
    </tr>`,
  );

  const body = html`
    <h1>Week of ${formatDayLabel(week)}</h1>
    <p class="status status-${status}">${STATUS_LABELS[status]}</p>
    <ul class="days">${days}</ul>
    <table>
      <thead><tr><th>Day</th><th>Project</th><th>Description</th><th>Hours</th><th></th></tr></thead>
      <tbody>${raw(rows)}</tbody>
    </table>
    <h2>By project</h2>
    <table>
      <thead><tr><th>Project</th><th>Hours</th><th>Amount</th></tr></thead>
      <tbody>${totals}</tbody>
    </table>`;
  sendHtml(ctx.res, 200, page(`Week of ${week}`, body));
};

const stylesheet = (ctx: Context): void => {
  ctx.res.writeHead(200, { "content-type": "text/css; charset=utf-8", "cache-control": "public, max-age=3600" });
  ctx.res.end(STYLESHEET);
};

export const registerPageRoutes = (router: Router): void => {
  router.add("GET", "/workspaces/:workspace/weeks/:week", weekPage);
  router.add("GET", "/static/site.css", stylesheet);
};
