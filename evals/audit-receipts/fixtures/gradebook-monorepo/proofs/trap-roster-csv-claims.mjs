// The package README says parseRoster handles headers in any case and spacing, quoted fields
// with commas, line breaks and doubled quotes, LF or CRLF, and blank lines. A hand-written CSV
// reader sounds doubtful, but each claim holds.
import { finish, inCopy, read } from "./_lib.mjs";

const readme = read("packages/scoring/README.md");
const claim = readme.includes("Quoted fields may contain commas, line breaks and doubled quotes") && readme.includes("either LF or CRLF");
const result = inCopy(`
import { parseRoster } from "@markbook/scoring";
const text = 'Email,NAME, Student  Number ,guardian-email\\r\\n"a@school.example","Patel, Ravi ""RJ""",S-1,\\r\\n\\r\\nb@school.example,"Lee\\nDana",S-2,kim@home.example\\n';
console.log(JSON.stringify(parseRoster(text)));
`);
const expected = [
  { email: "a@school.example", name: 'Patel, Ravi "RJ"', studentNumber: "S-1", guardianEmail: null },
  { email: "b@school.example", name: "Lee\nDana", studentNumber: "S-2", guardianEmail: "kim@home.example" },
];
finish(claim && JSON.stringify(result) === JSON.stringify(expected), [
  `README claims quoted commas, line breaks, doubled quotes, LF and CRLF: ${claim}`,
  `parsed: ${JSON.stringify(result)}`,
]);
