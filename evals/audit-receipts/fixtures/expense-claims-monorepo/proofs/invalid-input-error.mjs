// POST /claims validates with parseClaimPayload, which names the bad field ("lines[1].date: must be a date
// in YYYY-MM-DD form"), but the route catches every error and answers only "Invalid input". The CLI
// doesn't check dates itself, so an employee whose spreadsheet wrote 10/03/2026 sees
// "The API said: Invalid input" with no line or field.
import { appFetch, check, cliIo, load, testApp } from "./lib.mjs";

const { parseClaimPayload } = await load("services/api/src/validate.ts");
const { main } = await load("apps/cli/src/main.ts");
const { t, line } = await testApp();
const employee = t.addPerson(t.addCompany(), "employee");

const body = { title: "Trip", lines: [line(), line({ date: "10/03/2026" })] };
let cause = "";
try {
  parseClaimPayload(body);
} catch (error) {
  cause = error.message;
}
const res = await t.call("POST", "/claims", { token: employee.token, body });
const file = "date,category,description,amount,currency\n2026-03-10,travel,Train,18.00,EUR\n10/03/2026,travel,Taxi,12.00,EUR\n";
const { io, err } = cliIo(appFetch(t.app), { files: { "trip.csv": file }, token: employee.token });
const code = await main(["submit", "trip.csv"], io);
console.log("validator says:", cause, "| API says:", res.status, res.json, "| CLI prints:", err);
check(cause === "lines[1].date: must be a date in YYYY-MM-DD form", "the validator knows which field is wrong");
check(res.status === 400 && res.json.message === "Invalid input", "the response drops it");
check(code === 1 && err[0] === "The API said: Invalid input (invalid_input, HTTP 400)", "the employee sees only 'Invalid input'");
