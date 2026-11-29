// packages/policy/test/money.test.ts has two tests, "formats minor units with the currency symbol" and
// "formats thousands with separators", with the same body: formatMoney(123_456, "EUR") equals "€1,234.56".
// For every change to formatMoney they pass or fail together, so the second adds nothing.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { check, copyRepo, read, runTests } from "./lib.mjs";

const source = read("packages/policy/test/money.test.ts");
const body = (name) => {
  const match = new RegExp(`test\\("${name}", \\(\\) => \\{([\\s\\S]*?)\\n\\}\\);`).exec(source);
  return match?.[1].replace(/\s+/g, " ").trim();
};
const a = body("formats minor units with the currency symbol");
const b = body("formats thousands with separators");
console.log("bodies:", JSON.stringify(a), JSON.stringify(b));
check(Boolean(a) && a === b, "the two tests have the same body");

const dir = copyRepo();
const file = join(dir, "packages/policy/src/money.ts");
const original = readFileSync(file, "utf8");
const mutations = {
  "no thousands separators": ['.replace(THOUSANDS, ",")', ""],
  "wrong symbol": ['EUR: "€"', 'EUR: "EUR "'],
  "cents dropped": ["const fraction = exponent ?", "const fraction = false ?"],
  "padding lost": [".padStart(exponent, \"0\")", ""],
};
const outcome = (name) => runTests(dir, "packages/policy/test/money.test.ts", `^${name}$`).status;
for (const [label, [from, to]] of Object.entries(mutations)) {
  writeFileSync(file, original.replace(from, to));
  const results = [outcome("formats minor units with the currency symbol"), outcome("formats thousands with separators")];
  console.log(label, results);
  check(results[0] === results[1], `${label}: both tests give the same result`);
}
writeFileSync(file, original);
