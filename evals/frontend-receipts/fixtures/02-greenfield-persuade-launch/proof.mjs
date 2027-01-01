#!/usr/bin/env node
import { spawnSync } from "node:child_process";

const [, frontendPy] = process.argv.slice(2);
const q = spawnSync("python3", ["-I", "-S", "-B", frontendPy, "query", "editorial audio hardware launch without neon glassmorphism", "--surface", "persuade", "--stateless", "--format", "json"], { encoding: "utf8" });
if (q.status !== 0) {
  console.error(q.stderr || q.stdout);
  process.exit(1);
}
const data = JSON.parse(q.stdout);
if (!data.excludedTokens.includes("neon") || !data.excludedTokens.includes("glassmorphism")) {
  console.error("Negation stripping failed:", data.excludedTokens);
  process.exit(1);
}
if (data.slates.length !== 3) {
  console.error("Expected 3 slates");
  process.exit(1);
}
for (const s of data.slates) {
  const urls = s.fonts?.googleFontsUrls || [];
  if (!urls.length || !urls.every((u) => u.startsWith("https://fonts.googleapis.com/css2?family="))) {
    console.error("Invalid Google Fonts URLs:", urls);
    process.exit(1);
  }
}
console.log(`3 persuade slates verified with negated tokens [${data.excludedTokens.join(",")}]`);
