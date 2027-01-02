# Contributing

## Add a skill

1. Copy `template/SKILL.template.md` to `skills/<name>/SKILL.md`. The folder name and the `name` field must match, in lowercase letters, numbers and hyphens.
2. Add its test suite (`run.mjs`, `test_*.py`, `sandbox*.sb`, and `RESULTS.md`) in `evals/<name>/`. [docs/BENCHMARKING.md](docs/BENCHMARKING.md) explains the method.
3. Add a page at `docs/skills/<name>.md`, and a row in the README's skill table.
4. Add a `## <name> <version>` entry to `CHANGELOG.md` matching `metadata.version` in `SKILL.md`.
5. Run `node scripts/verify-all.mjs`.

## Rules for every skill

- **It stands alone.** People install one skill at a time, so don't refer to other skills or to files outside its folder. Shared Python safety helpers live in `scripts/shared/` and are copied into skills via `node scripts/sync-shared.mjs --sync <skill> <module.py>` (drift is blocked by `check-skills.mjs`).
- **It works for any project.** Don't assume a language, a framework or this repo. Use examples from more than one kind of project.
- **It stays small.** The installer copies the whole folder to users, so tests, fixtures and benchmark data go in `evals/<name>/`. Keep `SKILL.md` under 500 lines and about 5,000 tokens, and move long reference material to `references/`.
- **Every reference is routed.** Every `.md` file in `references/` must be reachable from `SKILL.md` (either directly or through an indexed sub-router), and every `scripts/<cli> <subcmd>` command documented in `SKILL.md` must exist in `scripts/`.
- **It works without a specific host.** Name a host's tool only as an example, and say what to do where it isn't available.
- **Its claims are measured.** Say how each number was produced, and publish weak results as plainly as strong ones.

## Pre-Release Review Gate (3 Lenses)

Before tagging `1.0.0` or shipping a major skill upgrade, run an independent review across all three lenses — not just Python code review:

1. **Lens 1 — Literal Routing & Agent Ergonomics:** Trace a real prompt from `SKILL.md` literally. Confirm there are no contradictory caps (such as `"Load 1–2 references max"` that conflict with required core + playbook loading), no dead or unreachable references, no missing CLI flags/subcommands, and no instructions that force an agent to hallucinate missing external tools or credentials.
2. **Lens 2 — Playbook Silos & Template Collapse:** Check that every reference playbook has real, non-overlapping craft guidance rather than thin boilerplate checklists, that examples are not copied verbatim as templates across outputs, and that the skill handles composite or cross-cutting tasks without collapsing into generic summaries.
3. **Lens 3 — Hostile-Input Script & Eval Blind Spots:** Test bundled scripts against hostile inputs (symlinks escaping the workspace, `git worktree` `.git` files, UTF-8 BOMs, paths with spaces, backticks/pipes/Markdown exfiltration in ledgers, SSRF redirect hops & IPv6 NAT64, pathological 5,000-line inputs for ReDoS). Verify `evals/<name>/` includes at least one clean-control fixture and does not spoon-feed the exact answers in fixture prompts.

In addition, complete **at least one real-world dogfood run** on an actual messy target (outside synthetic fixtures) before releasing `1.0.0`, and record any caveats in `evals/<name>/RESULTS.md`.

## Change a skill

1. Measure the change as [docs/BENCHMARKING.md](docs/BENCHMARKING.md) describes, tuning only on development data.
2. Raise `metadata.version` in the skill's frontmatter.
3. Update, in the same pull request:
   - `evals/<name>/RESULTS.md`, with the new numbers and what they can't show;
   - `docs/skills/<name>.md`, so its "What to expect" and "Results" describe the new version;
   - the README's row for the skill, if its headline changed;
   - `CHANGELOG.md` with `## <name> <version>`.
4. Run `node scripts/verify-all.mjs` (or `node scripts/verify-all.mjs --ci` on Linux) before opening a PR.

A skill's name is permanent once released, because people install it by name.

## Keep the skill list flat

Skills live directly in `skills/<name>/`. Large collections sometimes group them, as in `skills/engineering/<name>/`, and the skills CLI finds both. Group them only once the list is too long to scan, because moving a skill changes its path.
