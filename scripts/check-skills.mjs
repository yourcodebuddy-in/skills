#!/usr/bin/env node
// Checks that every skill in skills/ follows the repo's structural, routing,
// safety, and parity rules. Zero dependencies.
//   node scripts/check-skills.mjs [repo root]

import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(process.argv[2] ?? join(dirname(fileURLToPath(import.meta.url)), ".."));
const SKILLS = join(ROOT, "skills");
const SHARED_DIR = join(ROOT, "scripts", "shared");

// Limits from the Agent Skills specification.
const MAX_NAME = 64;
const MAX_DESCRIPTION = 1024;
const MAX_LINES = 500;
const MAX_TOKENS = 5000;
const CHARS_PER_TOKEN = 4;

// The installer copies a skill's whole folder to users. Past this, test data has probably slipped in.
const MAX_SKILL_BYTES = 500_000;
const BANNED_FOLDERS = new Set(["evals", "fixtures", "tests", "node_modules", "__pycache__"]);
const VENDORED_SCRIPTS = ["prescan.py", "fix_diff_guard.py", "_polyglot_core.py"];

// High-confidence nested/overlapping ReDoS regex patterns in Python source
const REDOS_PATTERNS = [
  { re: /\(\?:[^)]*\\s\+[^)]*\*[^)]*\)\?\\s\*/, label: "overlapping whitespace-capable quantifiers (polynomial ReDoS)" },
  { re: /\((?:\?:)?(?:\\.|\[[^\]]+\]|[^()|\\+*?\s])[+*]\)[+*]/, label: "nested quantifier group (exponential ReDoS)" },
  { re: /\((?:\?:)?[^()]*\.[+*][^()]*\)[+*]/, label: "quantified wildcard inside repeated group (exponential ReDoS)" },
];

function escapeRe(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function filesIn(folder) {
  return readdirSync(folder).flatMap((entry) => {
    const path = join(folder, entry);
    return statSync(path).isDirectory() ? filesIn(path) : [path];
  });
}

function field(frontmatter, name) {
  return frontmatter.match(new RegExp(`^${name}:\\s*(.+)$`, "m"))?.[1]?.trim();
}

function skillVersion(frontmatter) {
  const m = frontmatter.match(/^\s*version:\s*['"]?([^'"\n]+)['"]?/m);
  return m ? m[1].trim() : null;
}

function checkFrontmatter(name, frontmatter, add) {
  if (field(frontmatter, "name") !== name) add(`name field "${field(frontmatter, "name")}" doesn't match the folder`);
  if (name.length > MAX_NAME || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) add("folder name must be lowercase letters, numbers, and single hyphens");
  const description = field(frontmatter, "description") ?? "";
  if (!description) add("no description");
  if (description.length > MAX_DESCRIPTION) add(`description is ${description.length} characters, over ${MAX_DESCRIPTION}`);
  if (field(frontmatter, "license") !== "MIT") add("license field should be MIT");
  if (!skillVersion(frontmatter)) add("no metadata.version");
}

function checkLength(text, add) {
  const lines = text.split("\n").length;
  if (lines > MAX_LINES) add(`SKILL.md is ${lines} lines, over ${MAX_LINES}`);
  const tokens = Math.round(text.length / CHARS_PER_TOKEN);
  if (tokens > MAX_TOKENS) add(`SKILL.md is about ${tokens} tokens, over ${MAX_TOKENS}`);
}

// Relative links in a Markdown file must point at a file that exists inside the skill's folder.
function checkLinks(file, folder, add) {
  const where = file.slice(folder.length + 1);
  const content = readFileSync(file, "utf8").replace(/```[\s\S]*?```/g, "");
  for (const [, link] of content.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)) {
    if (/^[a-z]+:/.test(link)) continue;
    const target = resolve(dirname(file), link);
    if (!existsSync(target)) add(`broken link in ${where}: ${link}`);
    else if (!target.startsWith(`${folder}${sep}`)) add(`link leaves the skill's folder in ${where}: ${link}`);
  }
}

// Every file in references/ must be reachable from SKILL.md (direct link, sub-index link, or references/... mention).
function checkReferenceReachability(folder, add) {
  const refsDir = join(folder, "references");
  if (!existsSync(refsDir)) return;
  const allRefs = filesIn(refsDir).filter((f) => f.endsWith(".md"));
  if (!allRefs.length) return;

  const visited = new Set();
  const queue = [resolve(folder, "SKILL.md")];
  while (queue.length) {
    const cur = queue.shift();
    if (visited.has(cur) || !existsSync(cur)) continue;
    visited.add(cur);
    const raw = readFileSync(cur, "utf8");
    const noFences = raw.replace(/```[\s\S]*?```/g, "");
    for (const [, link] of noFences.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)) {
      if (/^[a-z]+:/.test(link)) continue;
      const target = resolve(dirname(cur), link);
      if (target.startsWith(`${folder}${sep}`) && existsSync(target) && statSync(target).isFile()) queue.push(target);
    }
    // Also recognize explicit references/.../*.md mentions (including inside subagent prompt blocks)
    for (const [, refRel] of raw.matchAll(/\b(references\/[a-z0-9_/-]+\.md)\b/gi)) {
      const target = resolve(folder, refRel);
      if (target.startsWith(`${folder}${sep}`) && existsSync(target) && statSync(target).isFile()) queue.push(target);
    }
    // And backticked sibling markdown filenames (e.g., `services.md` inside hunting.md/reviewer.md)
    for (const [, fname] of noFences.matchAll(/`((?:checklists\/)?[a-z0-9_-]+\.md)`/gi)) {
      for (const base of [dirname(cur), refsDir, join(refsDir, "checklists")]) {
        const target = resolve(base, fname);
        if (target.startsWith(`${folder}${sep}`) && existsSync(target) && statSync(target).isFile()) queue.push(target);
      }
    }
  }

  for (const ref of allRefs) {
    if (!visited.has(resolve(ref))) {
      add(`orphaned reference not routed from SKILL.md: ${ref.slice(folder.length + 1)} (link it in SKILL.md or remove it)`);
    }
  }
}

// Verify CLI scripts and subcommands documented in SKILL.md exist in scripts/.
function checkCliSubcommands(folder, skillText, files, add) {
  const scriptsDir = join(folder, "scripts");
  if (!existsSync(scriptsDir)) return;
  const scriptCorpus = files
    .filter((f) => f.startsWith(`${scriptsDir}${sep}`) && /\.(py|mjs|js)$/.test(f))
    .map((f) => readFileSync(f, "utf8"))
    .join("\n");
  if (!scriptCorpus) return;

  const missingScripts = new Set();
  for (const [, cliFile] of skillText.matchAll(/\bscripts\/([a-z0-9_-]+\.(?:py|mjs))\b/g)) {
    if (!existsSync(join(scriptsDir, cliFile)) && !missingScripts.has(cliFile)) {
      missingScripts.add(cliFile);
      add(`SKILL.md references missing script scripts/${cliFile}`);
    }
  }

  const checked = new Set();
  for (const [, cliFile, subcmd] of skillText.matchAll(
    /\bscripts\/([a-z0-9_-]+\.(?:py|mjs))\s+([a-z][a-z0-9-]{1,30})(?![A-Za-z0-9_./-])/g,
  )) {
    if (missingScripts.has(cliFile)) continue;
    const key = `${cliFile}:${subcmd}`;
    if (checked.has(key)) continue;
    checked.add(key);
    if (!scriptCorpus.includes(`"${subcmd}"`) && !scriptCorpus.includes(`'${subcmd}'`)) {
      add(`SKILL.md invokes 'scripts/${cliFile} ${subcmd}', but subcommand '${subcmd}' was not found in scripts/`);
    }
  }
}

// Static safety checks on bundled Python scripts (shell=True, unguarded urlopen, obvious ReDoS).
function checkScriptSafety(folder, files, add) {
  const scriptsDir = join(folder, "scripts");
  if (!existsSync(scriptsDir)) return;
  for (const file of files) {
    if (!file.startsWith(`${scriptsDir}${sep}`) || !file.endsWith(".py")) continue;
    const rel = file.slice(folder.length + 1);
    const lines = readFileSync(file, "utf8").split("\n");
    let inReCompile = false;
    let reDepth = 0;
    let reHasSafety = false;
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const prevTrimmed = i > 0 ? lines[i - 1].trim() : "";
      const hasSafetyComment = line.includes("# safety:") || prevTrimmed.includes("# safety:");

      if (/\bshell\s*=\s*True\b/.test(line) && !hasSafetyComment) {
        add(`${rel}:${i + 1} uses shell=True (use list argv in subprocess.run([...]) to prevent command injection)`);
      }
      if (
        (/\burllib\.request\.urlopen\s*\(/.test(line) ||
          /\bfrom\s+urllib\.request\s+import\b.*\burlopen\b/.test(line) ||
          (/(?<!def\s)(?<!\.)\burlopen\s*\(/.test(line) && !trimmed.startsWith("def "))) &&
        !hasSafetyComment
      ) {
        add(`${rel}:${i + 1} calls raw urllib.request.urlopen() without redirect/SSRF guard (use scripts/shared/_net_safety.py safe_fetch or add '# safety:' justification)`);
      }

      if (!inReCompile && /re\.compile\s*\(/.test(line)) {
        inReCompile = true;
        reDepth = 0;
        reHasSafety = hasSafetyComment;
      }
      if (inReCompile) {
        if (hasSafetyComment) reHasSafety = true;
        if (!reHasSafety) {
          for (const { re, label } of REDOS_PATTERNS) {
            if (re.test(line)) {
              add(`${rel}:${i + 1} regex may have ${label}; simplify quantifiers or verify linear time`);
            }
          }
        }
        const opens = (line.match(/\(/g) ?? []).length;
        const closes = (line.match(/\)/g) ?? []).length;
        reDepth += opens - closes;
        if (reDepth <= 0) {
          inReCompile = false;
          reDepth = 0;
          reHasSafety = false;
        }
      }
    }
  }
}

// Reject leaked personal local machine paths inside installable skills.
function checkPrivatePaths(folder, files, add) {
  for (const file of files) {
    if (!/\.(md|py|mjs|js|ya?ml|json)$/.test(file)) continue;
    const rel = file.slice(folder.length + 1);
    const text = readFileSync(file, "utf8");
    if (/\/Users\/[A-Za-z0-9._-]+\/|C:\\{1,2}Users\\{1,2}[A-Za-z0-9._-]+\\{1,2}/.test(text)) {
      add(`${rel} contains a personal local machine path (/Users/... or C:\\Users\\...) — use neutral paths`);
    }
  }
}

// Everything in the folder is copied to users, so it must stay small and hold no tests or test data.
function checkFolder(name, folder, files, add) {
  const bytes = files.reduce((sum, file) => sum + statSync(file).size, 0);
  if (bytes > MAX_SKILL_BYTES) add(`folder is ${bytes} bytes, over ${MAX_SKILL_BYTES}. Tests and data belong in evals/${name}/`);
  for (const file of files) {
    const banned = file.slice(folder.length + 1).split(sep).find((part) => BANNED_FOLDERS.has(part));
    if (banned) add(`${banned}/ doesn't belong in a skill, because it's copied to users. Move it to evals/${name}/`);
    if (file.endsWith(".md")) checkLinks(file, folder, add);
  }
}

// People install one skill at a time, so a skill can't rely on another.
function checkIndependence(name, files, skillNames, add) {
  for (const other of skillNames) {
    if (other === name) continue;
    // A one-word name can be an ordinary word, so it only counts when written as a command or code.
    const mention = other.includes("-") ? `(^|[^\\w-])${other}([^\\w-]|$)` : `[\`/$]${other}([\`\\s.,]|$)`;
    if (files.some((file) => /\.(md|ya?ml)$/.test(file) && new RegExp(mention, "m").test(readFileSync(file, "utf8")))) add(`mentions another skill, ${other}`);
  }
}

// Each skill needs its row, page, results, changelog version entry, and eval test/sandbox harness.
function checkRepoEntries(name, frontmatter, add) {
  const readme = readFileSync(join(ROOT, "README.md"), "utf8");
  if (!readme.includes(`(skills/${name}/SKILL.md)`)) add("no row in the README's skill table");
  if (!existsSync(join(ROOT, "docs/skills", `${name}.md`))) add(`no docs/skills/${name}.md`);

  const evalDir = join(ROOT, "evals", name);
  if (!existsSync(join(evalDir, "RESULTS.md"))) add(`no evals/${name}/RESULTS.md`);
  if (!existsSync(join(evalDir, "run.mjs"))) add(`no evals/${name}/run.mjs`);
  if (existsSync(evalDir)) {
    const entries = readdirSync(evalDir);
    if (!entries.some((e) => /^test_.*\.py$/.test(e))) add(`no evals/${name}/test_*.py unit test suite`);
    if (!entries.some((e) => /^sandbox.*\.sb$/.test(e))) add(`no evals/${name}/sandbox*.sb sandbox profile`);
  }

  const changelog = readFileSync(join(ROOT, "CHANGELOG.md"), "utf8");
  const ver = skillVersion(frontmatter);
  if (!new RegExp(`^## ${escapeRe(name)} `, "m").test(changelog)) add("no CHANGELOG.md entry");
  else if (ver && !new RegExp(`^## ${escapeRe(name)} ${escapeRe(ver)}(?:\\s|$)`, "m").test(changelog)) {
    add(`SKILL.md metadata.version is ${ver}, but CHANGELOG.md has no '## ${name} ${ver}' heading`);
  }
}

function checkSkill(name, skillNames, problems) {
  const folder = join(SKILLS, name);
  const add = (message) => problems.push(`${name}: ${message}`);
  const skillFile = join(folder, "SKILL.md");
  if (!existsSync(skillFile)) return add("no SKILL.md");

  const text = readFileSync(skillFile, "utf8");
  const frontmatter = text.match(/^---\n([\s\S]*?)\n---\n/)?.[1];
  if (!frontmatter) return add("SKILL.md has no frontmatter");

  checkFrontmatter(name, frontmatter, add);
  checkLength(text, add);
  const files = filesIn(folder);
  checkFolder(name, folder, files, add);
  checkReferenceReachability(folder, add);
  checkCliSubcommands(folder, text, files, add);
  checkScriptSafety(folder, files, add);
  checkPrivatePaths(folder, files, add);
  checkIndependence(name, files, skillNames, add);
  checkRepoEntries(name, frontmatter, add);
}

function checkVendoredParity(skillNames, problems) {
  for (const script of VENDORED_SCRIPTS) {
    const copies = skillNames
      .map((name) => ({ name, path: join(SKILLS, name, "scripts", script) }))
      .filter(({ path }) => existsSync(path));
    if (copies.length < 2) continue;
    const base = readFileSync(copies[0].path);
    for (const copy of copies.slice(1)) {
      if (!readFileSync(copy.path).equals(base)) {
        problems.push(`${copy.name}: scripts/${script} drifted from ${copies[0].name}/scripts/${script}`);
      }
    }
  }

  if (existsSync(SHARED_DIR)) {
    const sharedMods = readdirSync(SHARED_DIR).filter((f) => f.endsWith(".py") && statSync(join(SHARED_DIR, f)).isFile());
    for (const mod of sharedMods) {
      const canonical = readFileSync(join(SHARED_DIR, mod));
      for (const name of skillNames) {
        const dst = join(SKILLS, name, "scripts", mod);
        if (existsSync(dst) && !readFileSync(dst).equals(canonical)) {
          problems.push(`${name}: scripts/${mod} drifted from scripts/shared/${mod} (run: node scripts/sync-shared.mjs --sync-all)`);
        }
      }
    }
  }
}

const problems = [];
const skillNames = readdirSync(SKILLS).filter((entry) => statSync(join(SKILLS, entry)).isDirectory()).sort();
if (!skillNames.length) problems.push("no skills found");
for (const name of skillNames) checkSkill(name, skillNames, problems);
checkVendoredParity(skillNames, problems);

for (const problem of problems) console.log(`FAIL ${problem}`);
console.log(problems.length ? `${problems.length} problems` : `OK: ${skillNames.length} skill(s)`);
process.exit(problems.length ? 1 : 0);
