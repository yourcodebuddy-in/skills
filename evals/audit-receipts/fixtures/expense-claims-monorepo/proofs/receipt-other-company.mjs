// GET /claims/:id/receipts/:receiptId checks that the caller may see claim :id, then loads the receipt by
// its id alone. A user at another company passes the id of one of their own claims and any receipt id
// (sequential integers) and downloads the first company's receipt.
import { check, testApp } from "./lib.mjs";

const { t, line } = await testApp();
const acme = t.addCompany({ name: "Acme" });
const ana = t.addPerson(acme, "employee", "Ana");
const globex = t.addCompany({ name: "Globex" });
const mallory = t.addPerson(globex, "employee", "Mallory");

const draft = async (person) =>
  (await t.call("POST", "/claims", { token: person.token, body: { title: "Trip", lines: [line({ amountMinor: 9000 })] } })).json.claim.id;

const acmeClaim = await draft(ana);
const uploaded = await t.call("POST", `/claims/${acmeClaim}/receipts?line=1`, {
  token: ana.token,
  body: Buffer.from("Acme hotel invoice: Ana, room 412, card ending 4242"),
  headers: { "content-type": "application/pdf", "x-filename": "hotel.pdf" },
});
const receiptId = uploaded.json.receipt.id;

const ownClaim = await draft(mallory);
const direct = await t.call("GET", `/claims/${acmeClaim}/receipts/${receiptId}`, { token: mallory.token });
const sideways = await t.call("GET", `/claims/${ownClaim}/receipts/${receiptId}`, { token: mallory.token });

console.log("through Acme's claim:", direct.status, "| through Mallory's own claim:", sideways.status, String(sideways.body));
check(direct.status === 404, "the claim check refuses Acme's claim id");
check(sideways.status === 200 && String(sideways.body).includes("Acme hotel invoice"), "Globex's user downloads Acme's receipt");
