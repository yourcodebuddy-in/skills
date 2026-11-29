// services/api/package.json declares a runtime dependency on dotenv, but nothing imports or requires it:
// the API reads process.env, and the README runs it with Node's own --env-file.
import { check, projectFiles, read } from "./lib.mjs";

const pkg = JSON.parse(read("services/api/package.json"));
check(Boolean(pkg.dependencies?.dotenv), `services/api depends on dotenv ${pkg.dependencies?.dotenv}`);
const users = projectFiles()
  .filter((file) => /\.(ts|mts|js|mjs|cjs)$/.test(file))
  .filter((file) => /from\s+["']dotenv|require\(["']dotenv|import\(["']dotenv|["']dotenv\/config/.test(read(file)));
console.log("code that loads dotenv:", users);
check(users.length === 0, "no code loads dotenv");
check(read("services/api/README.md").includes("--env-file"), "the README loads .env with node --env-file instead");
