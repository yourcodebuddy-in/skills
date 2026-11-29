// Publishes @outlay/policy to npm. Run from the repository root after `npm run build`,
// on a clean main branch, with the version bumped and the changelog entry written.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { execa } from "execa";

const dir = join(process.cwd(), "packages/policy");
const { name, version } = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
const changelog = readFileSync(join(dir, "CHANGELOG.md"), "utf8");

if (!changelog.includes(`## ${version}`)) {
  console.error(`CHANGELOG.md has no entry for ${version}. Add one before publishing.`);
  process.exit(1);
}
if (!existsSync(join(dir, "dist/index.js"))) {
  console.error("dist/ is missing. Run `npm run build` first.");
  process.exit(1);
}

const tag = version.includes("-") ? "next" : "latest";
console.log(`Publishing ${name}@${version} with tag ${tag}`);
await execa("npm", ["publish", "--access", "public", "--tag", tag], { cwd: dir, stdio: "inherit" });
