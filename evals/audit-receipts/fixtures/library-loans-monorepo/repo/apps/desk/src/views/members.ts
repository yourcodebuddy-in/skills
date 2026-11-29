import { formatCents, formatDate } from "@shelfwise/circulation";
import type { Member } from "@shelfwise/circulation";

import type { Staff } from "../auth.ts";
import type { Fine } from "../store/fines.ts";
import type { HoldWithTitle } from "../store/holds.ts";
import type { LoanWithTitle } from "../store/loans.ts";
import { html } from "./html.ts";
import { notice, page } from "./layout.ts";

export const NOTIFY_CHOICES = [
  ["email", "Email"],
  ["text", "Text message"],
] as const;

export const membersView = (staff: Staff, query: string, sort: string, members: Member[]): string =>
  page(
    "Patrons",
    html`<h1>Patrons</h1>
<form method="get" action="/members">
  <label>Name or card <input name="q" value="${query}"></label>
  <label>Sort by <select name="sort">
    <option value="name" ${sort === "name" ? html`selected` : ""}>Name</option>
    <option value="card" ${sort === "card" ? html`selected` : ""}>Card number</option>
    <option value="joined" ${sort === "joined" ? html`selected` : ""}>Newest</option>
  </select></label>
  <button>Search</button>
</form>
${
  members.length === 0
    ? html`<p>No patrons match.</p>`
    : html`<ul class="results">${members.map(
        (member) =>
          html`<li><a href="/members/${member.id}">${member.familyName}, ${member.givenName}</a> · ${member.cardNumber}</li>`,
      )}</ul>`
}`,
    staff,
  );

export type MemberDetails = {
  member: Member;
  loans: LoanWithTitle[];
  holds: HoldWithTitle[];
  fines: Fine[];
  message: string | null;
  tone?: "ok" | "error";
};

const loansList = (loans: LoanWithTitle[]) =>
  loans.length === 0
    ? html`<p>Nothing checked out.</p>`
    : html`<ul>${loans.map((loan) => html`<li>${loan.title} · due ${formatDate(loan.dueOn)}</li>`)}</ul>`;

const holdsList = (holds: HoldWithTitle[]) =>
  holds.length === 0
    ? html`<p>No holds.</p>`
    : html`<ul>${holds.map(
        (hold) =>
          html`<li>${hold.title} · ${hold.status === "ready" ? `ready, pick up by ${formatDate(hold.pickupBy ?? "")}` : "waiting"}</li>`,
      )}</ul>`;

const finesList = (memberId: number, fines: Fine[]) =>
  fines.length === 0
    ? html`<p>Nothing owed.</p>`
    : html`<ul>${fines.map(
        (fine) => html`<li>${fine.reason} · ${formatCents(fine.amountCents - fine.paidCents)} left
  <form method="post" action="/members/${memberId}/payments">
    <input type="hidden" name="fineId" value="${fine.id}">
    <label>Amount paid <input name="amount" inputmode="decimal" required></label>
    <button>Record payment</button>
  </form></li>`,
      )}</ul>`;

export const memberView = (staff: Staff, details: MemberDetails): string => {
  const { member } = details;
  return page(
    `${member.givenName} ${member.familyName}`,
    html`<h1>${member.givenName} ${member.familyName}</h1>
${notice(details.message, details.tone)}
<p>Card ${member.cardNumber} · ${member.category} · card expires ${formatDate(member.cardExpiresOn)}</p>
<h2>Checked out</h2>
${loansList(details.loans)}
<h2>Holds</h2>
${holdsList(details.holds)}
<h2>Fines</h2>
${finesList(member.id, details.fines)}
<h2>Contact</h2>
<form method="post" action="/members/${member.id}/contact">
  <label>Email <input name="email" type="email" value="${member.email ?? ""}"></label>
  <label>Mobile <input name="phone" type="tel" value="${member.phone ?? ""}"></label>
  <label>Send notices by <select name="notifyBy">
    ${NOTIFY_CHOICES.map(
      ([value, label]) => html`<option value="${value}" ${member.notifyBy === value ? html`selected` : ""}>${label}</option>`,
    )}
  </select></label>
  <button>Save</button>
</form>`,
    staff,
  );
};
