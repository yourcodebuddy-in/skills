import assert from "node:assert/strict";
import { test } from "node:test";

import type { Member } from "@shelfwise/circulation";

import { render } from "../src/messages.ts";

const aMember = (overrides: Partial<Member> = {}): Member => ({
  id: 1,
  libraryId: 1,
  cardNumber: "21000000000017",
  givenName: "Ada",
  familyName: "Okafor",
  email: "ada@example.org",
  phone: null,
  notifyBy: "email",
  category: "adult",
  cardExpiresOn: "2028-05-01",
  ...overrides,
});

test("a hold-ready notice names the branch and the pickup date", () => {
  const rendered = render(
    "hold-ready",
    { holdId: 4, title: "Middlemarch", branch: "Eastside", pickupBy: "2026-03-17" },
    aMember({ givenName: "Cleo" }),
  );
  assert.equal(rendered.subject, "Middlemarch is ready for you");
  assert.match(rendered.body, /^Hello Cleo,/);
  assert.match(rendered.body, /at Eastside\. Please pick it up by Tue, Mar 17\./);
});

test("an overdue notice warns a patron who owes a lot", () => {
  const rendered = render("overdue", { title: "Middlemarch", dueOn: "2026-03-09", owedCents: 1250 }, aMember());
  assert.match(rendered.body, /You owe \$12\.50, so you can't borrow/);
});

test("an overdue notice doesn't warn a patron who owes a little", () => {
  const rendered = render("overdue", { title: "Middlemarch", dueOn: "2026-03-09", owedCents: 200 }, aMember());
  assert.doesNotMatch(rendered.body, /can't borrow/);
});

test("a lost-item notice gives the amount billed", () => {
  const rendered = render("lost-billed", { title: "Middlemarch", amountCents: 1799 }, aMember());
  assert.match(rendered.sms, /charged \$17\.99/);
});
